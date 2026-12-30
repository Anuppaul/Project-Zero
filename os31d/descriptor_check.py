"""Independent live descriptor-table oracle; no native emitter imports.

Called only on a paused QEMU guest: HMP provides loaded selector caches and
CPU table registers; QMP pmemsave supplies the physical pages.
"""
import re
import struct

PAGE = 4096


def _table(raw, reg):
    match = re.search(r'^'+reg+r'=\s*([0-9a-fA-F]+)\s+([0-9a-fA-F]+)',raw,re.M)
    assert match, (reg, raw)
    return tuple(int(x,16) for x in match.groups())


def _segment(raw, reg):
    match = re.search(r'^'+reg+r'\s*=\s*([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)',raw,re.M)
    assert match, (reg, raw)
    return tuple(int(x,16) for x in match.groups())


def _exact(actual, expected, name):
    if actual != expected:
        assert len(actual) == len(expected), (name,len(actual),len(expected))
        i = next(i for i,(x,y) in enumerate(zip(actual,expected)) if x != y)
        raise AssertionError((name,hex(i),actual[i],expected[i]))


def check(g,p,base,sections):
    gdt, idt, tss = (p+n*PAGE for n in (0x131,0x132,0x133))
    raw = g.qmp('human-monitor-command', **{'command-line':'info registers'})
    assert _table(raw,'GDT') == (gdt,39)
    assert _table(raw,'IDT') == (idt,4095)
    tr=_segment(raw,'TR')
    # QEMU TCG may cache the pre-LTR available type; physical GDT must
    # nevertheless have the architecturally required busy bit set.
    assert tr[:3] == (24,tss,103) and tr[3] in (0x00008900,0x00008b00),tr
    assert _segment(raw,'CS') == (8,0,0xffffffff,0x00af9b00),_segment(raw,'CS')
    for name in ('DS','ES','SS'):
        assert _segment(raw,name) == (16,0,0xffffffff,0x00cf9300),(name,_segment(raw,name))
    for name in ('FS','GS'):
        # Null selectors may retain ignored cached descriptor attributes.
        assert _segment(raw,name)[0] == 0,(name,_segment(raw,name))
    assert g.regs()['CPL']==0

    # Encode live descriptors by the Intel byte layout, independently from
    # the runtime builder. LTR must change available 0x89 to busy 0x8b.
    expected = bytearray(PAGE)
    expected[8:24] = bytes.fromhex('ffff0000009baf00 ffff00000093cf00')
    struct.pack_into('<HHBBBBII',expected,24,103,tss&0xffff,(tss>>16)&0xff,
                     0x8b,0,(tss>>24)&0xff,tss>>32,0)
    struct.pack_into('<HQ',expected,64,39,gdt)
    struct.pack_into('<HQ',expected,80,4095,idt)
    _exact(g.memory(gdt,PAGE),expected,'GDT/pseudodescriptors')
    expected = bytearray(PAGE)
    for offset,stack_page in ((4,0x13a),(36,0x13f),(44,0x144),(52,0x149)):
        struct.pack_into('<Q',expected,offset,p+stack_page*PAGE)
    struct.pack_into('<H',expected,102,104)
    _exact(g.memory(tss,PAGE),expected,'TSS')

    # Every entry has exact attributes. Read each target independently from
    # the image and classify it by the vector-specific stub instructions.
    code_size,code_rva,*_=sections['.text']
    text_base=base+code_rva
    code=g.memory(text_base,code_size)
    gate_page=g.memory(idt,PAGE)
    targets=[]
    for vector in range(256):
        lo,selector,ist,access,mid,hi,reserved=struct.unpack_from('<HHBBHII',gate_page,vector*16)
        expected_ist=3 if vector==2 else 2 if vector==8 else 0 if 32<=vector<48 else 1
        assert (selector,ist,access,reserved)==(8,expected_ist,0x8e,0),(vector,selector,ist,access,reserved)
        address=lo+(mid<<16)+(hi<<32)
        assert text_base<=address<text_base+code_size,(vector,hex(address))
        targets.append(address)
    assert len(set(targets[:49]))==49
    assert set(targets[48:])=={targets[48]}

    def decode_jump(address, prefix):
        off=address-text_base
        assert code[off:off+len(prefix)+1]==prefix+b'\xe9',(hex(address),prefix,code[off:off+16])
        dst=address+len(prefix)+5+struct.unpack_from('<i',code,off+len(prefix)+1)[0]
        assert text_base<=dst<text_base+code_size
        return dst

    error={8,10,11,12,13,14,17,21,29,30}
    destinations=set()
    for i,address in enumerate(targets[:32]):
        prefix=(b'' if i in error else b'\x6a\x00')+bytes((0x6a,i))
        destinations.add(decode_jump(address,prefix))
    destinations.add(decode_jump(targets[48],b'\x6a\x00\x68\xff\x00\x00\x00'))
    assert len(destinations)==1 and not destinations.intersection(targets)
    irq_dest={decode_jump(address,b'\x50\x51\x52\x57\xb9'+struct.pack('<I',i))
              for i,address in enumerate(targets[32:48])}
    assert len(irq_dest)==1 and not irq_dest.intersection(targets) and irq_dest!=destinations
    print(f'  live GDTR={gdt:#x}/39 IDTR={idt:#x}/4095 TR=0x18:{tss:#x}/103 busy; exact GDT/TSS pages and all 256 gates (49 distinct verified handler stubs)')
    return targets
