"""Independent actual VM PZAPP admission, W^X and reclamation oracle.

Observe read-only guest memory via QMP and hardware execute breakpoints. This
does not import native loader definitions or modify guest state. Fixtures are
disposable PZFS media; compare their bytes before and after native execution.
"""
import contextlib
import hashlib
import struct
import time
from pathlib import Path
import vm_check as v
import fixture

P=4096
NX=1<<63
ADDR=0x000ffffffffff000
ROOT=0x123000
SLOTS=0x375000
STEP=0x7000
CTRL=0x38a000
REPORT=Path(__file__).resolve().parent
PACKAGES=tuple((REPORT/f'app{i}.pza').read_bytes() for i in range(3))

def u64(raw,off=0):
    return struct.unpack_from('<Q',raw,off)[0]

def payload(i):
    raw=PACKAGES[i]
    magic,version,id,rights,length,entry,reserved=struct.unpack_from('<8s6I',raw)
    assert len(raw)==192 and (magic,version,id,rights,entry,reserved)==(b'PZAPP001',1,i,(5,6,0)[i],0,0)
    assert 0<length<=160 and not any(raw[32+length:])
    return raw[32:32+length]

def kernel_leaf(g,p,va,rw):
    table=p+ROOT
    for shift in (39,30,21,12):
        ent=u64(g.memory(table+8*((va>>shift)&511),8))
        if shift!=12:
            assert (ent&~(ADDR|0x20))==3,(hex(va),shift,hex(ent))
            table=ent&ADDR
            assert p+ROOT<=table<p+0x12d000
        else:
            assert ent&~0x60==va|NX|1|(2 if rw else 0),(hex(va),hex(ent),rw)

def cpu(g,pc,p,masked=False):
    assert g.remote(f'Z1,{pc:x},1')=='OK'
    assert g.remote('c').startswith('T05')
    assert g.remote(f'z1,{pc:x},1')=='OK'
    r=g.regs()
    assert (r['RIP'],r['CR3'],r['CPL'],r['R15'])==(pc,p+ROOT,0,p)
    assert r['CR0']&0x10000 and not r['CR4']&0x20000
    if masked:assert not r['RFL']&0x200
    return r

def slot_base(p,i):return p+SLOTS+i*STEP

def check_blank(g,p,i):
    at=slot_base(p,i)
    assert g.memory(at,STEP)==bytes(STEP),('nonzero blank slot',i)
    kernel_leaf(g,p,at+0x6000,True)

def check_sealed(g,p,i,phase='published'):
    at=slot_base(p,i)
    code=payload(i)
    raw=g.memory(at,STEP)
    assert raw[0x6000:]==code+b'\xcc'*(P-len(code)),('sealed code mismatch',i,phase)
    kernel_leaf(g,p,at+0x6000,False)
    # All other pages still have only their kernel RW/NX identity mapping.
    for off in range(0,0x6000,P):kernel_leaf(g,p,at+off,True)
    if phase=='prepublish':
        assert raw[:0x6000]==bytes(0x6000)
        return
    tables=bytearray(4*P)
    struct.pack_into('<2Q',tables,0,u64(g.memory(p+ROOT,8)),at+0x1000|7)
    struct.pack_into('<Q',tables,0x1000,at+0x2000|7)
    struct.pack_into('<Q',tables,0x2000,at+0x3000|7)
    struct.pack_into('<4Q',tables,0x3000,at+0x6000|5,at+0x4000|NX|7,0,at+0x5000|NX|7)
    if phase=='revoked':
        struct.pack_into('<Q',tables,8,0)
        struct.pack_into('<Q',tables,0x3000,0)
    # Compare all four tables, allowing hardware A/D on existing entries
    # (unused entries must stay exactly zero).
    actual=struct.unpack('<2048Q',raw[:0x4000])
    expected=struct.unpack('<2048Q',tables)
    for j,(x,y) in enumerate(zip(actual,expected)):
        assert (x&~0x60)==(y&~0x60) if y else x==0,('private page table',phase,i,j,hex(x),hex(y))
    if phase=='published':
        assert raw[0x4000:0x6000]==bytes(2*P),('data/stack not zeroed before entry',i)

def receipts(g,p,status,fileids,cleaned):
    raw=g.memory(p+CTRL,P)
    vals=struct.unpack_from('<8s7Q',raw)
    mask=sum(1<<i for i,s in enumerate(status) if s==1)
    assert vals==(b'PZLOAD01',mask,status.count(1),status.count(2),status.count(3),cleaned.bit_count(),cleaned,status.count(4)),vals
    expect=[]
    for i,s in enumerate(status):
        if s==1:
            expect.append((s,(5,6,0)[i],len(payload(i)),fileids[i]))
        else:
            expect.append((s,0,0,fileids[i]))
    assert [struct.unpack_from('<4Q',raw,64+32*i) for i in range(3)]==expect
    assert not any(raw[160:])
    return mask

def disk_scenario(name):
    root=[(fixture.DIR,0,b'',b'')]
    def f(i,b=None):return (fixture.FILE,1,f'app{i}.pza'.encode(),PACKAGES[i] if b is None else b)
    if name=='all':
        return root+[f(i) for i in range(3)],(1,1,1),(2,3,4)
    if name=='mixed':
        changed=bytearray(PACKAGES[1]);changed[32]^=1
        return root+[f(1,bytes(changed)),f(2)],(2,3,1),(0,2,3)
    if name=='corrupt':
        noncanonical=bytearray(PACKAGES[0]);noncanonical[-1]=1
        return root+[f(0,bytes(noncanonical)),f(1,PACKAGES[1][:-1]),(fixture.DIR,1,b'app2.pza',b'')],(3,3,3),(2,3,4)
    if name=='empty':return root,(2,2,2),(0,0,0)
    raise ValueError(name)

def run(name,labels):
    records,status,fileids=disk_scenario(name)
    disk=fixture.put_snapshot(fixture.make(),0,1,records)
    ids=[i for i,s in enumerate(status) if s==1]
    with contextlib.closing(v.Guest(256,False,initial=disk,vga='std')) as ref:
        marker=struct.unpack('<8sQQQ',ref.wait())
        magic,p,_,entry=marker
        assert magic==b'PZLIVE02'
        base=entry-labels['entry']
        assert p==base+labels['report']
        assert ref.disk.read_bytes()==disk
    starts=time.perf_counter()
    with contextlib.closing(v.Guest(256,True,initial=disk,vga='std')) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        def stop(label,masked=False):return cpu(g,base+labels[label],p,masked)
        stop('loader_init')
        # Exact immutable admitted package bytes must reside in the kernel
        # identity map read-only/nonexecuting; independent package fixture.
        for i,package in enumerate(PACKAGES):
            at=base+labels[f'app_package_{i}']
            assert g.memory(at,len(package))==package
            kernel_leaf(g,p,at&~(P-1),False)
            if (at+191)//P!=at//P:kernel_leaf(g,p,(at+191)&~(P-1),False)
            check_blank(g,p,i)
        fs_scratch=g.memory(p+0x1a0000,32)+g.memory(p+0x1a0100,256)
        touched=set()
        for i in ids:
            stop(f'loader_before_publish_{i}',True)
            check_sealed(g,p,i,'prepublish')
            for j in range(3):
                if j in touched:check_sealed(g,p,j)
                elif j!=i:check_blank(g,p,j)
            stop(f'loader_after_publish_{i}',True)
            check_sealed(g,p,i);touched.add(i)
        stop('apps_admitted')
        mask=receipts(g,p,status,fileids,0)
        assert g.memory(p+0x1a0000,32)+g.memory(p+0x1a0100,256)==fs_scratch
        for i in range(3):
            if i in ids:check_sealed(g,p,i)
            else:check_blank(g,p,i)
        stop('apps_retired')
        assert u64(g.memory(p+0x373008,8))==0
        receipts(g,p,status,fileids,0)
        for i in ids:check_sealed(g,p,i,'retired')
        stop('loader_cleanup_revoked',True)
        for i in range(3):
            if i in ids:check_sealed(g,p,i,'revoked')
            else:check_blank(g,p,i)
        cleaned=0
        for i in ids:
            stop(f'loader_cleanup_before_unseal_{i}',True)
            for j in range(3):
                if j in ids and not (cleaned>>j&1):check_sealed(g,p,j,'revoked')
                else:check_blank(g,p,j)
            stop(f'loader_cleanup_after_scrub_{i}',True)
            cleaned|=1<<i
            receipts(g,p,status,fileids,cleaned)
            check_blank(g,p,i)
        assert cleaned==mask
        stop('apps_cleaned')
        receipts(g,p,status,fileids,mask)
        for i in range(3):check_blank(g,p,i)
        g.remote('c',run=True)
        assert struct.unpack('<8sQQQ',g.wait())==marker
        assert g.finished_disk()==disk
    observed=('every hierarchy/guard/code byte exact, W^X transitions and scrub verified' if mask else 'all private slots remained unmapped and zero')
    print(f'PASS {name}: admission mask {mask:#x}, receipts {status}, {observed}, immutable allowlist, all slots RW/NX after cleanup, FS scratch/disk unchanged SHA256={hashlib.sha256(disk).hexdigest()}, debugger-assisted lifecycle {time.perf_counter()-starts:.3f}s',flush=True)

if __name__=='__main__':
    import layout,sys
    v.initialize()
    e,labels=layout.image()
    assert e==v.c.EFI
    for name in sys.argv[1:] or ('all','mixed','corrupt','empty'):
        run(name,labels)
