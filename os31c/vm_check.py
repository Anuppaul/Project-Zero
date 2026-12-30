"""Independent R31-C QEMU/OVMF verification: QMP RAM/CPU state, CPU fault log and serial."""
from pathlib import Path
import contextlib, gzip, hashlib, json, os, re, select, shutil, statistics, struct
import subprocess, tempfile, time, zlib

HERE = Path(__file__).resolve().parent
EFI = None
IMG = None
QEMU = os.environ.get('QEMU', 'qemu-system-x86_64')
CODE = Path(os.environ.get('OVMF_CODE','/usr/share/OVMF/OVMF_CODE_4M.fd')).resolve()
VARS = Path(os.environ.get('OVMF_VARS','/usr/share/OVMF/OVMF_VARS_4M.fd')).resolve()
MASK = (1<<64)-1
INVALID = (1<<63)+2

def digest(data):
    return hashlib.sha256(data).hexdigest()

def u64(b, pos):
    return struct.unpack_from('<Q', b, pos)[0]

def u32(b, pos):
    return struct.unpack_from('<I', b, pos)[0]

def channel(name):
    for suffix in ('.in','.out'):
        os.mkfifo(name+suffix,0o600)
    return [os.open(name+s, os.O_RDWR|os.O_NONBLOCK) for s in ('.in','.out')]

def readn(fd,n,timeout=5):
    until=time.monotonic()+timeout
    b=bytearray()
    while len(b)<n:
        if not select.select([fd],[],[],max(0,until-time.monotonic()))[0]:
            raise TimeoutError(('pipe',n,len(b),b[:64]))
        b.extend(os.read(fd,n-len(b)))
    return bytes(b)

class Guest:
    def __init__(self,ram,debug,nx=True):
        self.ram=ram
        self.tmp=tempfile.TemporaryDirectory()
        self.base=Path(self.tmp.name)
        self.log=self.base/'trace'
        self.log.touch()
        (self.base/'esp.img').write_bytes(IMG)
        shutil.copyfile(VARS,self.base/'vars.fd')
        self.tx,self.rx=channel(str(self.base/'serial'))
        self.fds=[self.tx,self.rx]
        opts=[]
        if os.getenv('QEMU_DATA'): opts+=['-L',os.path.abspath(os.environ['QEMU_DATA'])]
        if debug:
            self.gtx,self.grx=channel(str(self.base/'gdb'))
            self.fds.extend([self.gtx,self.grx])
            opts+=['-chardev','pipe,id=probe,path=gdb','-gdb','chardev:probe','-S']
        executable=shutil.which(QEMU)
        if not executable:raise FileNotFoundError(QEMU)
        args=[os.path.abspath(executable), *opts, '-machine','q35,accel=tcg','-cpu','qemu64,+nx' if nx else 'qemu64,-nx','-m',str(ram),
              '-nodefaults','-display','none','-nic','none','-no-reboot',
              '-drive',f'if=pflash,unit=0,format=raw,readonly=on,file={CODE}',
              '-drive','if=pflash,unit=1,format=raw,file=vars.fd',
              '-drive','if=none,format=raw,id=esp,snapshot=on,file=esp.img',
              '-device','virtio-blk-pci,drive=esp,bootindex=1','-d','int','-D','exceptions.log','-serial','pipe:serial',
              '-debugcon','file:trace','-global','isa-debugcon.iobase=0xe9','-qmp','stdio']
        self.start=time.perf_counter()
        self.proc=subprocess.Popen(args,cwd=self.base,stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
        self.out=self.proc.stdout
        self.inp=self.proc.stdin
        try:
            self.ident=self.receive()['QMP']['version']
            self.qmp('qmp_capabilities')
        except BaseException:
            self.proc.kill()
            self.proc.wait()
            self.release()
            raise

    def receive(self):
        if not select.select([self.out],[],[],10)[0]: raise TimeoutError('QMP')
        line=self.out.readline()
        if not line: raise RuntimeError(('QEMU stopped',self.proc.poll()))
        return json.loads(line)

    def qmp(self,cmd,**args):
        self.inp.write(json.dumps(dict(execute=cmd,arguments=args)).encode()+b'\n')
        while True:
            answer=self.receive()
            if 'event' in answer: continue
            assert 'return' in answer,answer
            return answer['return']

    def regs(self):
        raw=self.qmp('human-monitor-command',**{'command-line':'info registers'})
        return {k:int(v,16) for k,v in re.findall(r'\b([A-Z][A-Z0-9]+) *=([0-9A-Fa-f]+)',raw)}

    def memory(self,addr,n):
        assert 0<=addr<addr+n<=self.ram*1024**2
        self.qmp('pmemsave',val=addr,size=n,filename='read.bin')
        data=(self.base/'read.bin').read_bytes()
        assert len(data)==n
        return data

    def wait(self,expected_size=32):
        until=time.monotonic()+60
        while self.log.stat().st_size<expected_size:
            if time.monotonic()>until or self.proc.poll() is not None:
                raise RuntimeError(('boot failure',self.proc.poll(),self.log.read_bytes()))
            time.sleep(.005)
        marker=self.log.read_bytes()
        assert len(marker)==expected_size,marker
        return marker

    def close(self):
        try:
            if self.proc.poll() is None:self.qmp('quit')
            status=self.proc.wait(timeout=5)
            if status:raise RuntimeError(('QEMU exit',status))
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait()
            self.release()

    def release(self):
        self.inp.close()
        self.out.close()
        for fd in self.fds:os.close(fd)
        self.tmp.cleanup()

    # Remote serial protocol, over local FIFOs only. Hardware breakpoints
    # stop execution without writing a software breakpoint into guest code.
    def remote(self,s,run=False):
        b=s.encode()
        data=b'$'+b+b'#'+b'%02x'%(sum(b)%256)
        assert os.write(self.gtx,data)==len(data)
        assert readn(self.grx,1)==b'+'
        if run:return
        assert readn(self.grx,1,60)==b'$'
        reply=bytearray()
        while (c:=readn(self.grx,1))!=b'#': reply+=c
        assert int(readn(self.grx,2),16)==sum(reply)%256
        os.write(self.gtx,b'+')
        return reply.decode()

# Independent PE parser and physical page-table inspection. No native layout imports.
P=0x1000
ADDR=0x000ffffffffff000
NX=1<<63
ARENA=0x100000000
PTE_P=1
PTE_RW=2
PTE_US=4
PTE_PS=128
MAP_STATE=0x23000
PML4=0x123000
PDPT=0x124000
FIRST_PD=0x125000
FIRST_PT=0x129000
ARENA_PD=0x12d000
ARENA_PT=0x12e000
IDT=0x12f000
CONTROL=0x130000
DIAG=0x130100
FAULTS=0x130200
READY=b'Project Zero R31-C | resident ready | COM1 115200 8N1\r\n'
def align(x):
    return (x+P-1)&-P

def pe_layout(raw):
    assert raw[:2]==b'MZ'
    p=u32(raw,60)
    assert raw[p:p+4]==b'PE\0\0'
    machine,count,_,_,_,optsz,_=struct.unpack_from('<HHIIIHH',raw,p+4)
    assert machine==0x8664 and count==4 and optsz==240
    opt=p+24
    assert struct.unpack_from('<H',raw,opt)[0]==0x20b and u32(raw,opt+32)==P
    assert struct.unpack_from('<H',raw,opt+68)[0]==10
    sections={}
    for i in range(count):
        name,vs,va,rs,ro,_,_,_,_,f=struct.unpack_from('<8sIIIIIIHHI',raw,opt+optsz+i*40)
        name=name.rstrip(b'\0').decode()
        assert name not in sections and va%P==0 and ro+rs<=len(raw) and 0<vs
        sections[name]=(vs,va,rs,ro,f)
    assert list(sections)==['.text','.rdata','.data','.reloc']
    assert [sections[k][-1]&0xe0000000 for k in sections]==[0x60000000,0x40000000,0xc0000000,0x40000000]
    assert sections['.data'][0]==0x131000
    return u32(raw,opt+16),u32(raw,opt+56),u32(raw,opt+60),sections

def memory_oracle(raw,stride):
    rows=[]
    for off in range(0,len(raw),stride):
        kind,lo,virt,pages,attr=struct.unpack_from('<I4xQQQQ',raw,off)
        end=lo+pages*P
        assert lo%P==virt%P==0 and lo<end<=MASK
        rows.append((lo,end,kind,pages,attr))
    rows.sort()
    assert all(a[1]<=b[0] for a,b in zip(rows,rows[1:])),rows
    return rows

def capture(g,p,st,entry):
    er,sz,hs,sections=pe_layout(EFI)
    base=entry-er
    assert base%P==0 and p==base+sections['.data'][1]
    regs=g.regs()
    assert regs['R15']==p and regs['RSP']==p+0x22000
    assert regs['CPL']==0 and regs['HLT']==0 and regs['RFL']&0x600==0
    assert (regs['CR0']&((1<<31)|(1<<16)|1))==((1<<31)|(1<<16)|1)
    assert (regs['EFER']&0xd00)==0xd00 and regs['CR4']&((1<<17)|(1<<12)|(1<<7))==0
    # CPU register state—not merely recorded control-register snapshots.
    assert regs['CR3']==p+PML4
    table=bytearray(g.memory(st,120))
    assert table[:8]==b'IBI SYST' and u32(table,12)==120
    assert all(u64(table,i)==0 for i in (40,48,56,64,72,80,96))
    crc=u32(table,16);table[16:20]=bytes(4);assert crc==zlib.crc32(table)
    b=g.memory(p,256)
    assert struct.unpack_from('<8sIIQQQ',b)==(b'PZBOOT01',1,96,0,0,p+256)
    length,key,stride,version,count=struct.unpack_from('<QQQII',b,40)
    assert 0<length<=65536 and 40<=stride<=4096 and stride%8==0
    assert version==1 and count*stride==length
    assert struct.unpack_from('<5Q',b,72)==(0,0,12,p,1) and u64(b,112)==0
    phase,stack,flags,oldcr3,heartbeat=struct.unpack_from('<5Q',b,128)
    assert phase==2 and stack==p+0x22000 and flags&0x600==0 and oldcr3!=regs['CR3']
    raw=g.memory(p+256,length)
    rows=memory_oracle(raw,stride)
    usable=[s for s in rows if s[2]==7]
    assert usable and all(hi<=base or lo>=base+sz for lo,hi,_,_,_ in usable)
    expect=(b'PZMEM001',1,count,sum(s[3] for s in rows),sum(s[3] for s in usable),rows[-1][1],usable[0][0],len(usable),0)
    assert struct.unpack_from('<8sII6Q',b,192)==expect
    # Exact mapped immutable image bytes, including relocations excluded from these pages.
    assert g.memory(base,hs)==EFI[:hs]
    for name in ['.text','.rdata']:
        vs,va,rs,ro,_=sections[name]
        size=min(vs,rs)
        assert g.memory(base+va,size)==EFI[ro:ro+size],name
    # Entire image pages must be accounted as LoaderCode / LoaderData in firmware map.
    for addr in range(base,base+sz,P):
        assert any(lo<=addr and addr+P<=hi and kind in (1,2) for lo,hi,kind,_,_ in rows),hex(addr)
    print(f'  actual CR3={regs["CR3"]:#x} (old {oldcr3:#x}) CR0={regs["CR0"]:#x} EFER={regs["EFER"]:#x}')
    print(f'  exact code/constants and UEFI exit; map {count}x{stride}, key={key:#x}, SHA256={digest(raw)}')
    return base,sections,sz,regs,heartbeat,raw,rows

def diagnostic(g,p):
    b=g.memory(p+DIAG,128)
    assert b[:8]==b'PZMEM003'
    vals=struct.unpack_from('<15Q',b,8)
    names=('cr3','a','b','expected','observed','cr2','error','rip','resume','phase','tests','freed','pt_used','fill','drain')
    d=dict(zip(names,vals))
    assert d['cr3']==p+PML4 and d['phase']==1
    assert d['expected']==d['observed'] and 8<=d['observed']<=32
    assert d['a']!=d['b'] and d['a']%P==d['b']%P==0
    return d

def initial_allocator(base,size,rows):
    expected=bytearray(1<<20)
    for lo,hi,kind,pages,attr in rows:
        if kind!=7 or attr&NX:continue
        start=max(lo,0x100000)//P
        end=min(hi,0x100000000)//P
        if start<end:expected[start:end]=bytes([1])*(end-start)
    # Explicit reservation: no memory belonging to loader image admitted.
    expected[base//P:(base+align(size))//P]=bytes(align(size)//P)
    return expected

def allocator(g,p,base,size,rows,d):
    expected=initial_allocator(base,size,rows)
    init_free=expected.count(1)
    first=expected.find(b'\x01'); second=expected.find(b'\x01',first+1); third=expected.find(b'\x01',second+1)
    assert (d['a'],d['b'],d['freed'])==(first*P,second*P,third*P)
    for key in ('a','b'):
        addr=d[key]
        assert 0<addr<0x100000000 and expected[addr//P]==1,(key,addr)
        expected[addr//P]=3
    assert d['freed']%P==0 and 0<d['freed']<0x100000000
    assert d['freed'] not in (d['a'],d['b']) and expected[d['freed']//P]==1
    actual=g.memory(p+MAP_STATE,1<<20)
    if actual!=expected:
        off=next(i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b)
        raise AssertionError(('allocator mismatch',hex(off*P),actual[off],expected[off]))
    assert actual.count(2)==0 and actual.count(3)==2
    print(f'  all 1,048,576 frame states exact; initial conventional/nonruntime free={init_free}, mapped=2, freed frame={d["freed"]:#x}')

def walk_page_tables(g,p,cr3):
    # Read the complete declared page-table pool in one physical dump. Traverse
    # following memory-resident entries, not the image's report of mapped pages.
    pool=g.memory(p+PML4,12*P)
    allowed=set(range(p+PML4,p+ARENA_PT+P,P))
    assert cr3==p+PML4
    used=set()
    leaves={}
    phys=[]
    # Accessed and dirty bits are hardware-modifiable. Bits other than
    # P/RW/A/D/NX + physical address are not needed by this profile.
    admitted=ADDR|NX|0x63
    def visit(addr,level,prefix,rw,execute,user):
        assert addr in allowed and addr not in used,(hex(addr),level)
        used.add(addr)
        values=struct.unpack_from('<512Q',pool,addr-(p+PML4))
        for index,ent in enumerate(values):
            if not ent&PTE_P:
                assert ent==0,(level,hex(addr),index,hex(ent))
                continue
            assert ent&~admitted==0,(level,index,hex(ent))
            assert ent&PTE_US==0 and ent&PTE_PS==0
            va=prefix|(index<<(12+9*(level-1)))
            assert va<(1<<47),hex(va) # no upper-half mappings admitted
            child=ent&ADDR
            R=rw and bool(ent&PTE_RW)
            X=execute and not bool(ent&NX)
            U=user and bool(ent&PTE_US)
            if level>1:
                visit(child,level-1,va,R,X,U)
            else:
                assert child+P<=g.ram*1024**2,hex(child)
                assert va not in leaves and not (R and X) and not U,(hex(va),hex(ent))
                leaves[va]=(child,R,X)
                phys.append(child)
    visit(cr3,4,0,True,True,True)
    assert len(phys)==len(set(phys)),'physical page alias in leaf set'
    # Even unreferenced table slots must be pristine zeros.
    for addr in allowed-used:
        assert pool[addr-(p+PML4):addr-(p+PML4)+P]==bytes(P),hex(addr)
    return leaves,used,pool

def expected_map(base,sections,p,d):
    expected={}
    def add(start,n,rw,x):
        for off in range(0,align(n),P):
            address=start+off
            assert address not in expected
            expected[address]=(address,rw,x)
    add(base,P,False,False)
    for name,rw,x in [('.text',False,True),('.rdata',False,False),('.data',True,False)]:
        vs,va,_,_,_=sections[name]
        add(base+va,vs,rw,x)
    for off in (0x12000,0x22000):del expected[p+off]
    expected[p+IDT]=(p+IDT,False,False)
    expected[ARENA]=(d['a'],False,True)
    expected[ARENA+511*P]=(d['b'],True,False)
    return expected

def page_check(g,p,base,sections,d):
    leaves,used,pool=walk_page_tables(g,p,d['cr3'])
    expected=expected_map(base,sections,p,d)
    if leaves!=expected:
        missing=set(expected)-set(leaves);extra=set(leaves)-set(expected)
        wrong={hex(k):(leaves[k],expected[k]) for k in leaves.keys()&expected.keys() if leaves[k]!=expected[k]}
        raise AssertionError(('page map',list(map(hex,sorted(missing))),list(map(hex,sorted(extra))),wrong))
    # Confirm fixed topology and arena table identities from actual entries.
    def table(addr):return struct.unpack_from('<512Q',pool,addr-p-PML4)
    top=table(p+PML4)
    assert top[0]&ADDR==p+PDPT and not any(top[1:])
    pdpt=table(p+PDPT)
    assert pdpt[4]&ADDR==p+ARENA_PD and not any(pdpt[5:])
    for i,ent in enumerate(pdpt[:4]):
        if ent:assert ent&ADDR==p+FIRST_PD+i*P
    apd=table(p+ARENA_PD)
    assert apd[0]&ADDR==p+ARENA_PT and not any(apd[1:])
    apt=table(p+ARENA_PT)
    assert apt[0]&ADDR==d['a'] and apt[511]&ADDR==d['b'] and not any(apt[1:511])
    assert d['pt_used']==sum(p+FIRST_PT<=q<p+ARENA_PD for q in used)
    print(f'  all page tables: {len(used)} table pages, {len(leaves)} 4KiB leaves exact, no extra aliases/W+X/user mappings, arena only slots 0 + 511')
    return leaves,pool

def qemu_faults(g,cr3):
    """Parse independent TCG exception trace; select only faults under new CR3."""
    text=(g.base/'exceptions.log').read_text(errors='replace')
    blocks=re.split(r'(?m)(?=^\s*\d+: v=[0-9a-fA-F]{2} e=)',text)
    actual=[]
    for block in blocks:
        m=re.match(r'^\s*\d+: v=([0-9a-fA-F]+) e=([0-9a-fA-F]+) i=(\d+) cpl=(\d+) IP=([0-9a-fA-F]+):([0-9a-fA-F]+)',block)
        if not m:continue
        reg=re.search(r'CR0=([0-9a-fA-F]+) CR2=([0-9a-fA-F]+) CR3=([0-9a-fA-F]+) CR4=([0-9a-fA-F]+)',block)
        if not reg or int(reg[3],16)!=cr3:continue
        vector,error,i,cpl,cs,rip=m.groups()
        assert (int(vector,16),i,cpl)==(14,'0','0'),m.group(0)
        assert int(reg[1],16)&0x80010001==0x80010001
        efer=re.search(r'(?m)^EFER=([0-9a-fA-F]+)',block)
        assert efer and int(efer[1],16)&0xd00==0xd00
        actual.append((int(reg[2],16),int(error,16),int(rip,16)))
    return actual

def poll_bounds(base,sections):
    vs,va,rs,ro,_=sections['.text']
    code=EFI[ro:ro+min(vs,rs)]
    poll=bytes.fromhex('49ff87a0000000 f390')
    end=bytes.fromhex('66baf803 ec 440fb6e0')
    assert code.count(poll)==code.count(end)==1
    return base+va+code.index(poll),base+va+code.index(end)

def assert_poll(regs,p,bounds):
    assert regs['RSP']==p+0x22000 and regs['CPL']==0 and regs['HLT']==0
    assert bounds[0]<=regs['RIP']<bounds[1],(hex(regs['RIP']),bounds)
    assert regs['R15']==p and regs['CR3']==p+PML4

def idt_check(g,p,base,sections):
    raw=g.qmp('human-monitor-command',**{'command-line':'info registers'})
    idt=re.search(r'(?m)^IDT=\s*([0-9a-fA-F]+)\s+([0-9a-fA-F]+)',raw)
    gdt=re.search(r'(?m)^GDT=\s*([0-9a-fA-F]+)\s+([0-9a-fA-F]+)',raw)
    assert idt and gdt and int(idt[1],16)==p+IDT and int(idt[2],16)==0xfff
    assert int(gdt[1],16)==p+CONTROL and int(gdt[2],16)==23
    assert g.regs()['CS']==8 and g.regs()['SS']==16
    assert g.memory(p+CONTROL,24)==bytes.fromhex('0000000000000000 ffff0000009baf00 ffff00000093cf00')
    b=g.memory(p+IDT,4096)
    gates=[]
    vs,va,*_=sections['.text']
    for vector in range(256):
        lo,selector,ist,attr,mid,hi,rsv=struct.unpack_from('<HHBBHII',b,vector*16)
        address=lo|(mid<<16)|(hi<<32)
        assert (selector,ist,attr,rsv)==(8,0,0x8e,0)
        assert base+va<=address<base+va+vs
        gates.append(address)
    assert len(set(gates))==2 and gates[14]!=gates[0]
    assert all(x==gates[0] for i,x in enumerate(gates) if i!=14)
    print(f'  actual IDTR={int(idt[1],16):#x} GDTR={int(gdt[1],16):#x} PF gate target={gates[14]:#x}; all 255 others target one fail-stop handler')


def exercise(g,p,base,sections,heartbeat,raw):
    bounds=poll_bounds(base,sections)
    assert_poll(g.regs(),p,bounds)
    preamble=bytearray()
    while select.select([g.rx],[],[],0)[0]:preamble.extend(os.read(g.rx,65536))
    assert preamble.endswith(READY),preamble[-160:]
    g.qmp('cont')
    sequence=acc=denied=0
    delays=[]
    stream=bytes([0,255,1,0])+bytes(range(256))+os.urandom(64)
    receipts=hashlib.sha256()
    for value in stream:
        t=time.perf_counter_ns()
        assert os.write(g.tx,bytes([value]))==1
        ack=readn(g.rx,32)
        delays.append((time.perf_counter_ns()-t)/1e6)
        if value:
            sequence+=1
            x=acc^value
            acc=(((x<<7)|(x>>57))+sequence)&MASK
        else:denied+=1
        assert struct.unpack('<8sQQQ',ack)==(b'PZACK002',value,sequence,acc),ack
        receipts.update(ack)
    time.sleep(.04)
    g.qmp('stop')
    m=g.memory(p,256)
    assert u64(m,160)>heartbeat and u64(m,128)==2
    assert struct.unpack_from('<3Q',m,168)==(sequence,acc,denied)
    assert g.memory(p+256,len(raw))==raw
    q=g.memory(p+0x11000,0x490)
    assert struct.unpack_from('<8sIIQQ',q)==(b'PZOSQ001',32,0,sequence+1,0)
    assert q[32:1056]==bytes(1024) and q[0x470:]==ack
    assert_poll(g.regs(),p,bounds)
    assert g.log.stat().st_size==32 and not select.select([g.rx],[],[],0)[0]
    print(f'  continued serial ACKs={len(stream)} accepted={sequence} denied={denied} heartbeat={heartbeat}->{u64(m,160)} queue=empty')
    print(f'  serial host roundtrip ms median={statistics.median(delays):.3f} p95={sorted(delays)[int(.95*len(delays))]:.3f}')
    print('  input SHA256',digest(stream),'response SHA256',receipts.hexdigest())

def serial_only():
    # Distinct i440FX/IDE boot, serial pipe only (no QMP, port-e9 or debugger).
    with tempfile.TemporaryDirectory() as td:
        disk=Path(td)/'esp.img';disk.write_bytes(IMG)
        variables=shutil.copyfile(VARS,Path(td)/'vars.fd')
        argv=[QEMU]
        if os.getenv('QEMU_DATA'):argv+=['-L',os.environ['QEMU_DATA']]
        argv+=['-machine','pc,accel=tcg','-cpu','qemu64,+nx','-m','384','-nodefaults','-no-reboot','-nic','none','-display','none','-monitor','none','-serial','stdio',
               '-drive',f'format=raw,if=pflash,unit=0,readonly=on,file={CODE}',
               '-drive',f'format=raw,if=pflash,unit=1,file={variables}',
               '-drive',f'format=raw,if=ide,index=0,snapshot=on,file={disk}']
        proc=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
        try:
            seen=bytearray();deadline=time.monotonic()+60
            while not seen.endswith(READY):
                seen.extend(readn(proc.stdout.fileno(),1,max(0,deadline-time.monotonic())))
                assert len(seen)<65536
            stream=bytes(range(255,-1,-1))*2+os.urandom(512)
            total=stamp=0
            receipts=hashlib.sha256()
            for cmd in stream:
                assert proc.stdin.write(bytes([cmd]))==1
                packet=readn(proc.stdout.fileno(),32)
                if cmd:
                    total+=1
                    stamp^=cmd
                    stamp=((stamp*128)%(2**64)+stamp//(2**57)+total)%(2**64)
                want=b'PZACK002'+b''.join(n.to_bytes(8,'little') for n in (cmd,total,stamp))
                assert packet==want,(packet.hex(),want.hex())
                receipts.update(packet)
            assert not select.select([proc.stdout],[],[],.05)[0] and proc.poll() is None
            print(f'PASS independent i440FX/IDE 384MiB serial-only {len(stream)} replies {total} accepted {len(stream)-total} denied')
            print('  input SHA256',digest(stream),'response SHA256',receipts.hexdigest())
        finally:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()

def full_arena_checkpoint(g):
    # Hardware breakpoint only, at independent unique image byte pattern.
    # No guest memory/register writes. Inspect all 512 mappings at peak.
    er,size,hs,sections=pe_layout(EFI)
    base=u64(EFI,u32(EFI,60)+24+24)
    p=base+sections['.data'][1]
    vs,va,rs,off,_=sections['.text']
    code=EFI[off:off+min(rs,vs)]
    sig=bytes.fromhex('41bc01000000 48b80000000001000000')
    assert code.count(sig)==1
    pc=base+va+code.index(sig)
    assert 'qXfer:features:read+' in g.remote('qSupported')
    assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
    assert g.remote('?').startswith('T05')
    assert g.remote(f'Z1,{pc:x},1')=='OK'
    assert g.remote('c').startswith('T05')
    assert g.remote(f'z1,{pc:x},1')=='OK'
    r=g.regs()
    assert r['RIP']==pc and r['R15']==p and r['CR3']==p+PML4
    assert g.memory(pc,len(sig))==sig and g.log.stat().st_size==0
    d=g.memory(p+DIAG,128)
    assert d[:8]==b'PZMEM003' and struct.unpack_from('<2Q',d,112)==(510,0)
    assert u64(d,32)==u64(d,40)==12 and u64(d,80)==0
    b=g.memory(p,256)
    length,key,stride,version,count=struct.unpack_from('<QQQII',b,40)
    assert version==1 and count*stride==length
    raw=g.memory(p+256,length)
    rows=memory_oracle(raw,stride)
    state=initial_allocator(base,size,rows)
    first=[i for i,x in enumerate(state) if x==1][:512]
    assert len(first)==512
    frames=[first[0]]+first[2:]+[first[1]]
    assert len(frames)==512
    expected=expected_map(base,sections,p,{'a':first[0]*P,'b':first[1]*P})
    for slot,index in enumerate(frames):
        state[index]=3
        expected[ARENA+slot*P]=(index*P,slot==511,slot==0)
    actual,used,_=walk_page_tables(g,p,p+PML4)
    assert actual==expected and len(set(frames))==512
    assert g.memory(p+MAP_STATE,1<<20)==state and state.count(3)==512
    # Read every frame's complete physical bytes. Combine adjacent frames into
    # one transfer for each contiguous segment of conventional memory.
    slots={frame:slot for slot,frame in enumerate(frames)}
    i=0
    while i<len(first):
        j=i+1
        while j<len(first) and first[j]==first[j-1]+1:j+=1
        block=g.memory(first[i]*P,(j-i)*P)
        for k,index in enumerate(first[i:j]):
            slot=slots[index]
            if slot==0:want=bytes.fromhex('b879563412c30000')
            elif slot==511:want=struct.pack('<Q',0x50335a504d454d42)
            else:want=struct.pack('<Q',slot)
            assert block[k*P:(k+1)*P]==want+bytes(P-8),slot
        i=j
    print(f'  independent peak checkpoint at {pc:#x}: {len(actual)} exact 4KiB leaves, all 512 mapped frame states, 510 RO/NX interior slots, slot0 RX and slot511 RW/NX, complete 2MiB contents exact')
    g.remote('c',run=True)

def nx_refusal():
    # Actual emulated CPU without NX; require fail-stop after UEFI exit.
    with contextlib.closing(Guest(256,False,nx=False)) as g:
        marker=g.wait()
        status,attempts,p=struct.unpack_from('<3Q',marker,8)
        assert marker[:8]==b'PZFAIL02' and status==0x8000000000000015 and attempts==1
        g.qmp('stop')
        r=g.regs()
        assert r['HLT']==1 and r['EFER']&(1<<11)==0
        assert g.memory(p+DIAG,8)==b'PZMEM003' and u64(g.memory(p+DIAG,16),8)==0
        report=g.memory(p,256)
        assert u64(report,128)==MASK and u64(report,152)==r['CR3']
        assert struct.unpack_from('<4Q',report,160)==(0,0,0,0)
        firmware_serial=bytearray()
        while select.select([g.rx],[],[],0)[0]:firmware_serial.extend(os.read(g.rx,65536))
        assert READY not in firmware_serial and b'PZACK002' not in firmware_serial
        assert os.write(g.tx,b'\x7f')==1
        g.qmp('cont')
        assert not select.select([g.rx],[],[],.1)[0]
        g.qmp('stop')
        assert g.regs()['HLT']==1 and g.log.stat().st_size==32
        print('PASS no-NX CPU q35/256MiB: actual fail-stop before tables activated, CPU halted, no resident serial work')


def run(ram,checkpoint=False):
    print('RAM MiB',ram,'peak debugger checkpoint' if checkpoint else 'unmodified boot')
    with contextlib.closing(Guest(ram,checkpoint)) as g:
        if checkpoint:full_arena_checkpoint(g)
        try:
            marker=g.wait()
        except BaseException:
            print('  boot exception trace tail:')
            print('\n'.join((g.base/'exceptions.log').read_text(errors='replace').splitlines()[-50:]))
            raise
        ms=(time.perf_counter()-g.start)*1000
        magic,p,st,entry=struct.unpack('<8sQQQ',marker)
        assert magic==b'PZLIVE02',(magic,marker.hex())
        time.sleep(.04)
        g.qmp('stop')
        base,sections,size,regs,beat,raw,rows=capture(g,p,st,entry)
        d=diagnostic(g,p)
        allocator(g,p,base,size,rows,d)
        leaves,pool=page_check(g,p,base,sections,d)
        idt_check(g,p,base,sections)
        fault_check(g,p,base,sections,d)
        exercise(g,p,base,sections,beat,raw)
        assert page_check(g,p,base,sections,d)[0]==leaves
        allocator(g,p,base,size,rows,d)
        assert diagnostic(g,p)==d
        assert qemu_faults(g,d['cr3'])==fault_records(g,p,d)
        if not checkpoint:print(f'  process launch to protected resident marker {ms:.1f} ms')
        print('  PASS protected resident boot, mapping/allocations, actual page-fault recovery and continued serial execution')

def fault_records(g,p,d):
    return list(struct.iter_unpack('<QQQ',g.memory(p+FAULTS,d['observed']*24)))

def fault_check(g,p,base,sections,d):
    # Exact externally specified fault matrix. Locate the protected instructions
    # from their unique literal diagnostic setup pattern in the actual image,
    # without importing a layout generator or consulting guest record pointers.
    ro=base+sections['.rdata'][1]
    er=pe_layout(EFI)[0]
    expected=[
        (ARENA,17,'fetch'),
        (ARENA,3,'write'),
        (ARENA,3,'write'),
        (ARENA,17,'fetch'),
        (ARENA+511*P,0,'read'),
        (p+0x12000,0,'read'),
        (p+0x22000,0,'read'),
        (0,0,'read'),
        (base+er,3,'write'),
        (ro,3,'write'),
        (p+IDT,3,'write'),
        (d['a'],0,'read'),
    ]
    vs,va,rs,off,_=sections['.text']
    code=EFI[off:off+min(rs,vs)]
    setup=re.compile(rb'\x48\x8d\x0d(.{4})\x49\x89\x4e\x40\x48\x8d\x0d(.{4})\x49\x89\x4e\x48\x49\xff\x46\x20',re.S)
    insns=[]
    for m in setup.finditer(code):
        pos=m.end()
        assert m.start()+7+struct.unpack('<i',m[1])[0]==pos
        assert code[pos:pos+3] in (b'\xc6\x00\x90',b'\x48\x8b\x00')
        assert code[pos+3]==0xe9
        assert m.start()+18+struct.unpack('<i',m[2])[0]==pos+8
        insns.append((base+va+pos,code[pos:pos+3]))
    assert len(insns)==10
    oracle=[]
    it=iter(insns)
    for addr,error,kind in expected:
        if kind=='fetch':rip=addr
        else:
            rip,opcode=next(it)
            assert opcode==({'write':b'\xc6\x00\x90','read':b'\x48\x8b\x00'}[kind])
        oracle.append((addr,error,rip))
    assert next(it,None) is None
    records=fault_records(g,p,d)
    cpu=qemu_faults(g,d['cr3'])
    assert d['expected']==d['observed']==len(oracle)==12
    assert (d['tests'],d['resume'],d['fill'],d['drain'])==(13,0,510,510)
    assert (d['cr2'],d['error'],d['rip'])==oracle[-1] and g.regs()['CR2']==oracle[-1][0]
    assert records==oracle,('record mismatch',records,oracle)
    assert cpu==oracle,('independent CPU fault trace mismatch',cpu,oracle)
    for i,(addr,error,rip) in enumerate(cpu,1):
        print(f'    actual #PF {i:02d}: error={error:#04x} CR2={addr:#010x} RIP={rip:#010x}')
    assert g.memory(d['a'],P)==bytes.fromhex('b879563412c30000')+bytes(P-8)
    assert g.memory(d['b'],P)==struct.pack('<Q',0x50335a504d454d42)+bytes(P-8)
    print('  exactly 12 hardware #PF events under new CR3; all match expected address/error/RIP and guest records; final frame bytes exact')
    print(f'  checked arena API calls={d["tests"]}, extension filled={d["fill"]}, drained={d["drain"]}')

def initialize():
    global EFI,IMG
    EFI=(HERE/'BOOTX64.EFI').read_bytes()
    IMG=gzip.decompress((HERE/'project-zero-r31c.img.gz').read_bytes())
    # Independently traverse and verify disk's actual boot file, GPT and FAT.
    import sys
    sys.path.insert(0,str(HERE.parent/'os31-boot'))
    from audit_media import parse
    payload,_=parse(IMG)
    assert payload==EFI
    print(subprocess.check_output([QEMU,'-version'],text=True).splitlines()[0])
    for name,b in [('OVMF_CODE',CODE.read_bytes()),('OVMF_VARS',VARS.read_bytes()),('disk',IMG),('EFI',EFI)]:
        print(name,'SHA256',digest(b))

def unarmed_fault_refusal():
    # Deliberately reattempt the last fault after normal initialization. The
    # debugger changes only execution registers of a disposable VM. Even the
    # same CR2/error/RIP must be refused once the continuation is disarmed.
    with contextlib.closing(Guest(256,True)) as g:
        er,size,hs,sections=pe_layout(EFI)
        base=u64(EFI,u32(EFI,60)+48)
        pc=poll_bounds(base,sections)[0]
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        assert g.remote(f'Z1,{pc:x},1')=='OK'
        assert g.remote('c').startswith('T05')
        assert g.remote(f'z1,{pc:x},1')=='OK'
        magic,p,st,entry=struct.unpack('<8sQQQ',g.wait())
        assert magic==b'PZLIVE02' and g.regs()['RIP']==pc
        d=diagnostic(g,p)
        records=fault_records(g,p,d)
        addr,error,rip=records[-1]
        assert d['resume']==0 and addr==d['a'] and error==0
        assert g.memory(rip,3)==bytes.fromhex('488b00')
        assert g.remote('P0='+struct.pack('<Q',addr).hex())=='OK'
        assert g.remote('P10='+struct.pack('<Q',rip).hex())=='OK'
        assert g.regs()['RAX']==addr and g.regs()['RIP']==rip
        g.remote('c',run=True)
        marker=g.wait(64)
        assert struct.unpack('<8sQQQ',marker[32:])==(b'PZFAIL02',0x8000000000000015,1,p)
        time.sleep(.02)
        g.qmp('stop')
        assert g.regs()['HLT']==1 and g.regs()['CR3']==d['cr3']
        assert g.memory(p+DIAG,128)==b'PZMEM003'+struct.pack('<15Q',*d.values())
        assert qemu_faults(g,d['cr3'])==records+[records[-1]]
        print('PASS reattempt of identical hardware page fault after disarm: refused and halted, controlled count unchanged')

if __name__=='__main__':
    import argparse
    if not __debug__:raise RuntimeError('assertions required')
    ap=argparse.ArgumentParser()
    ap.add_argument('--ram',type=int,nargs='+',default=[256,512])
    ap.add_argument('--no-serial-only',action='store_true')
    ap.add_argument('--no-peak',action='store_true')
    ap.add_argument('--no-nx-refusal',action='store_true')
    ap.add_argument('--no-unarmed-fault',action='store_true')
    args=ap.parse_args()
    initialize()
    for amount in args.ram:run(amount)
    if not args.no_peak:run(256,True)
    if not args.no_serial_only:serial_only()
    if not args.no_nx_refusal:nx_refusal()
    if not args.no_unarmed_fault:unarmed_fault_refusal()
