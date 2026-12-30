"""Independent actual QEMU/OVMF R31-F integration oracle."""
from pathlib import Path
import sys,struct,contextlib,time,gzip,hashlib,select,os,statistics,re,subprocess,importlib.util
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r31c_vm',HERE.parent/'os31c/vm_check.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
sys.path.insert(0,str(HERE.parent/'os31d'))
import exception_check
sys.path.insert(0,str(HERE))
import space_check,ipc_check
P=4096
D=0x134100
READY=b'Project Zero R31-F | resident ready | COM1 115200 8N1\r\n'

def initialize():
    c.EFI=(HERE/'BOOTX64.EFI').read_bytes()
    c.IMG=gzip.decompress((HERE/'project-zero-r31f.img.gz').read_bytes())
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
    assert sections['.data'][0]==0x192000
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

VA=0x8000000000
SCHED=0x14a000
ROOTS=0x150000
STEP=0x6000

def gate_target(raw,n):
    lo,sel,ist,attr,mid,hi,res=struct.unpack_from('<HHBBHII',raw,n*16)
    assert sel==8 and res==0
    return lo|(mid<<16)|(hi<<32),ist,attr

def descriptors(g,p,base,sections):
    gd,idd,tss=p+0x131000,p+0x132000,p+0x133000
    raw=g.qmp('human-monitor-command',**{'command-line':'info registers'})
    for label,address,limit in [('GDT',gd,55),('IDT',idd,4095)]:
        m=re.search(r'(?m)^'+label+r'=\s*([0-9a-fA-F]+)\s+([0-9a-fA-F]+)',raw)
        assert m and (int(m[1],16),int(m[2],16))==(address,limit)
    r=g.regs();assert r['TR']==24 and r['CS']==8 and r['SS']==16
    b=bytearray(P)
    b[8:24]=bytes.fromhex('ffff0000009baf00 ffff00000093cf00')
    struct.pack_into('<HHBBBBII',b,24,103,tss&0xffff,(tss>>16)&255,0x8b,0,(tss>>24)&255,tss>>32,0)
    b[40:56]=bytes.fromhex('ffff000000f3cf00 ffff000000fbaf00')
    struct.pack_into('<HQ',b,64,55,gd);struct.pack_into('<HQ',b,80,4095,idd)
    assert g.memory(gd,P)==b
    b=bytearray(P)
    for off,top in ((4,0x13a000),(36,0x13f000),(44,0x144000),(52,0x149000)):
        struct.pack_into('<Q',b,off,p+top)
    struct.pack_into('<H',b,102,104)
    assert g.memory(tss,P)==b
    raw=g.memory(idd,P);targets=[]
    vs,va,*_=sections['.text']
    for n in range(256):
        target,ist,attr=gate_target(raw,n)
        assert ist==(3 if n==2 else 2 if n==8 else 0 if 32<=n<48 or n==0x80 else 1)
        assert attr==(0xee if n==0x80 else 0x8e)
        assert base+va<=target<base+va+vs-10*P
        targets.append(target)
    assert len(set(targets))==50
    assert all(targets[n]==targets[48] for n in range(48,256) if n!=0x80)
    print('  live sealed GDT/TSS/IDT: exact 256 gates, sole DPL3 INT80, user CS 0x33 SS 0x2b')
    return raw

def capture(g,p,base,sections,size,hs):
    bounds=c.poll_bounds(base,sections);regs=pause_poll(g,p,bounds)
    assert regs['CPL']==0 and regs['CR0']&0x80010009==0x80010001 and regs['EFER']&0xd00==0xd00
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
    d=c.diagnostic(g,p);assert d['observed']==12 and d['fill']==d['drain']==510
    c.allocator(g,p,base,size,rows,d)
    leaves,used,pool=c.walk_page_tables(g,p,regs['CR3'])
    expected=c.expected_map(base,sections,p,d)
    for off in (0x135000,0x13a000,0x13f000,0x144000,0x149000):del expected[p+off]
    for off in (0x131000,0x132000):expected[p+off]=(p+off,False,False)
    assert leaves==expected
    print(f'PASS {g.ram}MiB: {len(leaves)} exact supervisor leaves, 7 kernel guards, no W+X')
    descriptors(g,p,base,sections)
    exception_check.verify(g,p,base,c.EFI)
    space_check.check(g,p,base,sections,c.EFI)
    ipc_check.check(g,p,base,sections,c.EFI)
    return bounds,b,raw

def ready(g):
    magic,p,st,entry=struct.unpack('<8sQQQ',g.wait())
    assert magic==b'PZLIVE02'
    er,size,hs,sections=pe();base=entry-er
    assert p==base+sections['.data'][1] and base%P==0
    bounds,b,raw=capture(g,p,base,sections,size,hs)
    return p,base,sections,bounds,b,raw

def run(ram):
    with contextlib.closing(c.Guest(ram,False)) as g:
        p,base,sections,bounds,b,raw=ready(g)
        records=g.memory(p+SCHED,0x2000)
        ipc_records=g.memory(p+0x18c000,0x6000)
        old=timer(g,p)
        preamble=bytearray()
        while select.select([g.rx],[],[],0)[0]:preamble.extend(os.read(g.rx,65536))
        assert preamble.endswith(READY),preamble[-160:]
        g.qmp('cont')
        time.sleep(.12)
        seq=acc=denied=0;delays=[];receipts=hashlib.sha256()
        stream=bytes(range(256))*2
        for value in stream:
            t=time.perf_counter_ns()
            assert os.write(g.tx,bytes([value]))==1
            ack=c.readn(g.rx,32);delays.append((time.perf_counter_ns()-t)/1e6)
            if value:
                seq+=1;x=acc^value;acc=(((x<<7)|(x>>57))+seq)&c.MASK
            else:denied+=1
            assert struct.unpack('<8sQQQ',ack)==(b'PZACK002',value,seq,acc)
            receipts.update(ack)
        pause_poll(g,p,bounds);new=timer(g,p)
        assert new[0]>old[0] and new[1]>old[1]
        assert g.memory(p+SCHED,0x2000)==records
        assert g.memory(p+0x18c000,0x6000)==ipc_records
        m=g.memory(p,256)
        assert struct.unpack_from('<3Q',m,168)==(seq,acc,denied) and c.u64(m,160)>c.u64(b,160)
        assert g.memory(p+256,length:=len(raw))==raw and g.log.stat().st_size==32
        irqs=sum(x[0]==0x20 for root in [p+c.PML4]+[p+ROOTS+i*STEP for i in range(10)] for x in events(g,root))
        assert irqs==new[0],(irqs,new)
        print(f'PASS continued kernel service after 8 task faults, {irqs} actual IRQ0, tick {old[0]}->{new[0]}, exact scheduler and IPC records retained; 512 ACKs median {statistics.median(delays):.3f} ms p95 {sorted(delays)[int(.95*len(delays))]:.3f} ms; SHA256 {receipts.hexdigest()}')

def breakpoint(g,addr):
    assert g.remote(f'Z1,{addr:x},1')=='OK'
    assert g.remote('c').startswith('T05')
    assert g.remote(f'z1,{addr:x},1')=='OK'
    r=g.regs();assert r['RIP']==addr
    return r

def active_checkpoint():
    # Hardware breakpoints only; no guest code edits.
    with contextlib.closing(c.Guest(256,True)) as g:
        er,size,hs,sections=pe()
        base=c.u64(c.EFI,c.u32(c.EFI,60)+24+24)
        p=base+sections['.data'][1]
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        r=breakpoint(g,VA)
        assert (r['CPL'],r['CS'],r['SS'],r['CR3'],r['RSP'])==(3,0x33,0x2b,p+ROOTS,VA+0x4000)
        assert r['CR0']&8 and r['RFL']&0x3200==0x200 and r['TR']==24
        assert all(r[x]==0 for x in ('RAX','RBX','RCX','RDX','RSI','RDI','RBP','R8','R9','R10','R11','R12','R13','R14','R15'))
        print(f'PASS active Ring3 hardware checkpoint CR3={r["CR3"]:#x}, RIP={r["RIP"]:#x}, RSP={r["RSP"]:#x}, CS=0x33 SS=0x2b IOPL0 and CR0.TS')
        idt=g.memory(p+0x132000,P)
        irq=gate_target(idt,32)[0];syscall=gate_target(idt,0x80)[0]
        g.qmp('inject-nmi')
        for name,target in [('INT80',syscall)]:
            r=breakpoint(g,target)
            assert r['CPL']==0 and r['CS']==8 and r['RSP']==p+0x13a000-40
            assert p+ROOTS<=r['CR3']<p+ROOTS+10*STEP and (r['CR3']-p-ROOTS)%STEP==0
            rip,cs,flags,rsp,ss=struct.unpack('<5Q',g.memory(r['RSP'],40))
            assert VA<=rip<VA+P and cs==0x33 and ss==0x2b and flags&0x3200==0x200
            assert VA+0x3000<=rsp<=VA+0x4000
            print(f'PASS actual {name} privilege entry on TSS.RSP0={p+0x13a000:#x}: hardware frame RIP={rip:#x} CS={cs:#x} RSP={rsp:#x} SS={ss:#x}')
        g.remote('c',run=True)
        p2,base2,_,bounds,_,_=ready(g);assert p2==p and base2==base
        n=g.memory(p+0x134000,200)
        assert c.u64(n,64)==1 and c.u64(n,56)==5 and c.u64(n,72)==0
        frame,rsp,rip,cs,flags,ss=struct.unpack_from('<6Q',n,152)
        assert frame==p+0x149000-56 and VA<=rip<VA+P and VA+0x3000<=rsp<=VA+0x4000
        assert cs==0x33 and ss==0x2b and flags&0x3200==0x200
        assert any(e[0]==2 and e[3]==3 and e[4]==rip for e in events(g,p+ROOTS))
        print(f'PASS actual injected Ring3 NMI switched to IST3={frame:#x}, returned to user task and all tasks retired')

def policy_negative():
    # Redirect an actual user instruction's supervisor-read probe to the
    # other subject's private physical data, with no guest code writes.
    # The workload should be blocked AND native admission should refuse
    # the altered expected fault witness.
    with contextlib.closing(c.Guest(256,True)) as g:
        er,size,hs,sections=pe()
        base=c.u64(c.EFI,c.u32(c.EFI,60)+48);p=base+sections['.data'][1]
        vs,va,rs,off,_=sections['.text']
        page=c.EFI[off+vs-8*P:off+vs-7*P]
        # The task2 final load is followed by UD2 and page padding.
        needle=bytes.fromhex('488b00 0f0b')
        assert page.count(needle)==1
        fault=VA+page.index(needle)
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        r=breakpoint(g,fault)
        assert r['CPL']==3 and r['CR3']==p+ROOTS+2*STEP and r['RAX']==p+0x18d000
        target=p+ROOTS+STEP+0x4000
        assert g.remote('P0='+struct.pack('<Q',target).hex())=='OK'
        g.remote('c',run=True)
        marker=g.wait()
        assert struct.unpack('<8sQQQ',marker)==(b'PZFAIL02',0x8000000000000015,1,p)
        time.sleep(.02);g.qmp('stop')
        assert g.regs()['HLT']==1 and g.regs()['CR3']==p+c.PML4
        control=struct.unpack('<8s16Q',g.memory(p+SCHED,136))
        assert control[0]==b'PZSCH001' and control[1]==0 and control[6:8]==(2,8)
        row=struct.unpack('<32Q',g.memory(p+0x14b000+2*256,256))
        assert row[0]==4 and row[6:10]==(14,5,fault,target)
        assert events(g,p+ROOTS+2*STEP)[-1]==(14,5,0,3,fault,target)
        for i in range(10):
            rec=struct.unpack('<32Q',g.memory(p+0x14b000+i*256,256))
            assert rec[0]==(3 if i<2 else 4)
        space_check.check(g,p,base,sections,c.EFI)
        print(f'PASS altered cross-task access denied with hardware #PF5; all tasks retired; native readiness refused modified witness')
    
def kernel_negative():
    with contextlib.closing(c.Guest(256,True)) as g:
        exception_check.inject_terminal(g,c.EFI,'pf','49ff87a0000000 f390')
        p=g.regs()['R15']
        control=struct.unpack('<8s16Q',g.memory(p+SCHED,136))
        assert control[0]==b'PZSCH001' and control[1]==0 and control[6:8]==(2,8)
        print('PASS R31-F still fail-stops an unarmed CPL0 fault, rather than misclassifying it as a user task fault')

if __name__=='__main__':
    initialize()
    for ram in (256,512):run(ram)
    active_checkpoint()
    c.serial_only()
    policy_negative()
    kernel_negative()
