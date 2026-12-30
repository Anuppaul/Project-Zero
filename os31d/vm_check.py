"""Independent actual QEMU/OVMF R31-D integration oracle."""
from pathlib import Path
import sys,struct,contextlib,time,gzip,hashlib,select,os,statistics,re,subprocess,importlib.util
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r31c_vm',HERE.parent/'os31c/vm_check.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
import descriptor_check,exception_check
P=4096
D=0x134100
READY=b'Project Zero R31-D | resident ready | COM1 115200 8N1\r\n'

def initialize():
    c.EFI=(HERE/'BOOTX64.EFI').read_bytes()
    c.IMG=gzip.decompress((HERE/'project-zero-r31d.img.gz').read_bytes())
    c.READY=READY
    sys.path.insert(0,str(HERE.parent/'os31-boot'))
    from audit_media import parse
    assert parse(c.IMG)[0]==c.EFI
    print(subprocess.check_output([c.QEMU,'-version'],text=True).splitlines()[0])
    for name,b in [('OVMF_CODE',c.CODE.read_bytes()),('OVMF_VARS',c.VARS.read_bytes()),('disk',c.IMG),('EFI',c.EFI)]:
        print(name,'SHA256',c.digest(b))

def pe():
    raw=c.EFI
    p=c.u32(raw,60);opt=p+24
    assert raw[:2]==b'MZ' and raw[p:p+4]==b'PE\0\0'
    assert struct.unpack_from('<HH',raw,p+4)==(0x8664,4)
    assert struct.unpack_from('<H',raw,opt)[0]==0x20b and c.u32(raw,opt+32)==P
    assert struct.unpack_from('<H',raw,opt+68)[0]==10
    sections={}
    for i in range(4):
        name,vs,va,rs,ro,_,_,_,_,f=struct.unpack_from('<8sIIIIIIHHI',raw,opt+240+i*40)
        name=name.rstrip(b'\0').decode()
        assert name not in sections and va%P==0 and ro+rs<=len(raw)
        sections[name]=(vs,va,rs,ro,f)
    assert list(sections)==['.text','.rdata','.data','.reloc']
    assert [sections[k][-1]&0xe0000000 for k in sections]==[0x60000000,0x40000000,0xc0000000,0x40000000]
    assert sections['.data'][0]==0x14a000
    return c.u32(raw,opt+16),c.u32(raw,opt+56),c.u32(raw,opt+60),sections

def pause_poll(g,p,bounds):
    for _ in range(40):
        g.qmp('stop')
        r=g.regs()
        if r['RSP']==p+0x22000 and bounds[0]<=r['RIP']<bounds[1]:
            assert r['R15']==p and r['CR3']==p+c.PML4 and r['RFL']&0x600==0x200
            return r
        g.qmp('cont');time.sleep(.005)
    raise AssertionError(('not in resident poll',r))

def timer(g,p):
    b=g.memory(p+D,0x88)
    vals=struct.unpack('<8s16Q',b)
    magic,ticks,cycles,ns,rem,irq,unexpected,s7,s15,eoi,slave,apic,after,flags,begin,end,mask=vals
    assert magic==b'PZTMR001' and ticks>=8 and ticks==irq==eoi
    assert cycles==ticks*11932 and (ns,rem)==divmod(cycles*10**9,1193182)
    assert unexpected==s7==s15==slave==mask==0,vals
    assert not after&0x800 and flags&5==5 and end-begin>=8 and ticks>=end
    return ticks,ns,flags,apic,after

def events(g,cr3):
    text=(g.base/'exceptions.log').read_text(errors='replace')
    blocks=re.split(r'(?m)(?=^\s*\d+: v=[0-9a-fA-F]{2} e=)',text)
    out=[]
    for b in blocks:
        m=re.match(r'^\s*\d+: v=([0-9a-fA-F]+) e=([0-9a-fA-F]+) i=(\d+) cpl=(\d+) IP=([0-9a-fA-F]+):([0-9a-fA-F]+)',b)
        reg=re.search(r'CR0=([0-9a-fA-F]+) CR2=([0-9a-fA-F]+) CR3=([0-9a-fA-F]+) CR4=([0-9a-fA-F]+)',b)
        if m and reg and int(reg[3],16)==cr3:
            out.append((int(m[1],16),int(m[2],16),int(m[3]),int(m[4]),int(m[6],16),int(reg[2],16)))
    return out

def run(ram):
    with contextlib.closing(c.Guest(ram,False)) as g:
        marker=g.wait()
        magic,p,st,entry=struct.unpack('<8sQQQ',marker)
        assert magic==b'PZLIVE02'
        er,size,hs,sections=pe();base=entry-er
        assert p==base+sections['.data'][1] and base%P==0
        bounds=c.poll_bounds(base,sections)
        regs=pause_poll(g,p,bounds)
        assert regs['CPL']==0 and regs['CR0']&0x80010001==0x80010001 and regs['EFER']&0xd00==0xd00
        b=g.memory(p,256)
        assert struct.unpack_from('<8sIIQQQ',b)==(b'PZBOOT01',1,96,0,0,p+256)
        length,key,stride,version,count=struct.unpack_from('<QQQII',b,40)
        assert version==1 and count*stride==length and length<=65536 and stride>=40
        assert c.u64(b,128)==2 and c.u64(b,136)==p+0x22000
        raw=g.memory(p+256,length);rows=c.memory_oracle(raw,stride)
        assert g.memory(base,hs)==c.EFI[:hs]
        for name in ('.text','.rdata'):
            vs,va,rs,off,_=sections[name]
            assert g.memory(base+va,min(vs,rs))==c.EFI[off:off+min(vs,rs)]
        d=c.diagnostic(g,p)
        assert d['observed']==12 and d['fill']==d['drain']==510
        c.allocator(g,p,base,size,rows,d)
        leaves,used,pool=c.walk_page_tables(g,p,regs['CR3'])
        expected=c.expected_map(base,sections,p,d)
        for off in (0x135000,0x13a000,0x13f000,0x144000,0x149000):del expected[p+off]
        for off in (0x131000,0x132000):expected[p+off]=(p+off,False,False)
        assert leaves==expected
        print(f'PASS {ram}MiB q35: {len(leaves)} exact non-WX leaves, 7 guard pages; sealed GDT/IDT, TSS RW/NX')
        descriptor_check.check(g,p,base,sections)
        exception_check.verify(g,p,base,c.EFI)
        old=timer(g,p)
        exception_check.nmi_test(g,p,base,c.EFI)
        preamble=bytearray()
        while select.select([g.rx],[],[],0)[0]:preamble.extend(os.read(g.rx,65536))
        assert preamble.endswith(READY),preamble[-160:]
        g.qmp('cont')
        time.sleep(.30)
        seq=acc=denied=0;delays=[];receipts=hashlib.sha256()
        stream=bytes(range(256))*2
        for value in stream:
            t=time.perf_counter_ns()
            assert os.write(g.tx,bytes([value]))==1
            ack=c.readn(g.rx,32)
            delays.append((time.perf_counter_ns()-t)/1e6)
            if value:
                seq+=1;x=acc^value;acc=(((x<<7)|(x>>57))+seq)&c.MASK
            else:denied+=1
            assert struct.unpack('<8sQQQ',ack)==(b'PZACK002',value,seq,acc)
            receipts.update(ack)
        pause_poll(g,p,bounds)
        new=timer(g,p)
        assert new[0]>old[0] and new[1]>old[1]
        nb=g.memory(p+0x134000,200)
        assert c.u64(nb,64)==1 and c.u64(nb,56)==5 and c.u64(nb,72)==0
        m=g.memory(p,256)
        assert struct.unpack_from('<3Q',m,168)==(seq,acc,denied) and c.u64(m,160)>c.u64(b,160)
        assert g.memory(p+256,length)==raw and g.log.stat().st_size==32
        ev=events(g,p+c.PML4)
        irqs=[x for x in ev if x[0]==0x20]
        assert len(irqs)==new[0],(len(irqs),new)
        assert all(x[1:4]==(0,0,0) for x in irqs)
        print(f'PASS actual PIC/PIT IRQ0 count={new[0]} (TCG trace agrees); ticks {old[0]}->{new[0]}, ns {old[1]}->{new[1]}, APIC_BASE {new[3]:#x}->{new[4]:#x}')
        print(f'PASS 512 serial responses during IRQ delivery; median {statistics.median(delays):.3f} ms p95 {sorted(delays)[int(.95*len(delays))]:.3f} ms; response SHA256 {receipts.hexdigest()}')

if __name__=='__main__':
    initialize()
    for ram in (256,512):run(ram)
    c.serial_only()
    exception_check.negative_tests(c.Guest,c.EFI)
