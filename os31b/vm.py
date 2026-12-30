"""External QEMU/OVMF acceptance. Only guest RAM is inspected, over QMP/pipe."""
from pathlib import Path
import contextlib, gzip, hashlib, json, os, re, select, shutil, statistics, struct
import subprocess, tempfile, time, zlib

HERE = Path(__file__).resolve().parent
EFI = (HERE/'BOOTX64.EFI').read_bytes()
IMG = gzip.decompress((HERE/'project-zero-r31b.img.gz').read_bytes())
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
    def __init__(self,ram,debug):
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
        args=[os.path.abspath(executable), *opts, '-machine','q35,accel=tcg','-m',str(ram),
              '-nodefaults','-display','none','-nic','none','-no-reboot',
              '-drive',f'if=pflash,unit=0,format=raw,readonly=on,file={CODE}',
              '-drive','if=pflash,unit=1,format=raw,file=vars.fd',
              '-drive','if=none,format=raw,id=esp,snapshot=on,file=esp.img',
              '-device','virtio-blk-pci,drive=esp,bootindex=1','-serial','pipe:serial',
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
        assert 0<addr<addr+n<=self.ram*1024**2
        self.qmp('pmemsave',val=addr,size=n,filename='read.bin')
        data=(self.base/'read.bin').read_bytes()
        assert len(data)==n
        return data

    def wait(self):
        until=time.monotonic()+60
        while self.log.stat().st_size<32:
            if time.monotonic()>until or self.proc.poll() is not None:
                raise RuntimeError(('boot failure',self.proc.poll(),self.log.read_bytes()))
            time.sleep(.005)
        marker=self.log.read_bytes()
        assert len(marker)==32,marker
        return struct.unpack('<8sQQQ',marker)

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

# Independent PE offsets plus exact call patterns, no loader imports.
PE=u32(EFI,60)+24
BASE=u64(EFI,PE+24)
TEXT=PE+240
RVA=u32(EFI,TEXT+12)
OFFSET=u32(EFI,TEXT+20)
CODE_BYTES=EFI[OFFSET:OFFSET+u32(EFI,TEXT+8)]
DATA=u32(EFI,TEXT+80+12)
assert EFI[TEXT:TEXT+5]==b'.text' and EFI[TEXT+80:TEXT+85]==b'.data'
assert u32(EFI,TEXT+80+8)==0x22000 and u32(EFI,PE+16)==RVA
def unique(s):
    p=bytes.fromhex(s)
    assert CODE_BYTES.count(p)==1
    return RVA+CODE_BYTES.index(p)
GET=unique('41 ff 56 38')
EXIT=unique('41 ff 96 e8 00 00 00')
POLL=unique('49 ff 87 a0 00 00 00 f3 90')
END=unique('66 ba f8 03 ec 44 0f b6 e0')

def probe(g, inject):
    # The debugger run targets the preferred load base in this OVMF profile.
    # Normal runs discover the base from the guest and check it against RAM.
    assert 'qXfer:features:read+' in g.remote('qSupported')
    assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
    assert g.remote('?').startswith('T05')
    addrs=[BASE+x for x in (GET,GET+4,EXIT,EXIT+7)]
    def stop_at(pc):
        assert g.remote(f'Z1,{pc:x},1')=='OK'
        assert g.remote('c').startswith('T05')
        assert g.remote(f'z1,{pc:x},1')=='OK'
        regs=g.regs()
        assert regs['RIP']==pc,(pc,regs)
        return regs
    for n in range(1,min(inject+1,4)+1):
        r=stop_at(addrs[0])
        p=r['R15']
        assert p==BASE+DATA
        before=g.memory(p,256)
        assert u64(before,40)==65536 and u64(before,104)==n-1
        assert [r[k] for k in ('RCX','RDX','R8','R9')]==[p+40,p+256,p+48,p+56]
        assert u64(g.memory(r['RSP']+32,8),0)==p+64
        get_target=u64(g.memory(r['R14'],64),56)
        mapped=stop_at(get_target)
        assert u64(g.memory(mapped['RSP'],8),0)==addrs[1]
        assert mapped['RCX']==p+40 and mapped['RDX']==p+256
        assert stop_at(addrs[1])['RAX']==0
        meta=g.memory(p,256)
        key=u64(meta,48)
        raw=g.memory(p+256,u64(meta,40))
        r=stop_at(addrs[2])
        assert r['RDX']==key and r['RCX']==u64(meta,24)!=0 and r['R14']==u64(meta,80)
        assert r['RSP']%16==0 and r['RSP']!=p+0x22000
        assert g.memory(p+256,len(raw))==raw
        bs=g.memory(r['R14'],240)
        st=g.memory(r['R13'],120)
        assert st[:8]==b'IBI SYST' and u64(st,96)==r['R14'] and bs[:8]==b'BOOTSERV'
        assert u64(bs,56)==get_target and u64(bs,232)
        if n<=inject:
            # Spoil only the *guest test invocation's* key argument. OVMF
            # itself rejects it. The image and return register stay intact.
            value=struct.pack('<Q',key^1).hex()
            assert g.remote('P3='+value)=='OK'
            assert g.regs()['RDX']==key^1
        target=u64(bs,232)
        called=stop_at(target)
        assert called['RCX']==r['RCX'] and called['RDX']==key^(n<=inject)
        assert u64(g.memory(called['RSP'],8),0)==addrs[3]
        result=stop_at(addrs[3])['RAX']
        print(f'  attempt={n} GetMemoryMap_PC={get_target:#x} map_key={key:#x} sent={called["RDX"]:#x} exit_PC={target:#x} ExitBootServices={result:#018x}')
        assert result==(INVALID if n<=inject else 0)
        assert g.memory(p+256,len(raw))==raw
        if result==0:
            assert u64(g.memory(r['R13'],120),96)==0
    g.remote('c',run=True)
    return raw

def snapshot(g,p,st,entry,previous,attempts):
    base=entry-RVA
    assert p==base+DATA
    r=g.regs()
    assert r['R15']==p and r['RSP']==p+0x22000
    assert base+POLL<=r['RIP']<base+END and r['CPL']==0 and r['HLT']==0
    assert not (r['RFL']&0x600) and r['EFER']&0x400
    assert g.memory(entry,len(CODE_BYTES))==CODE_BYTES
    # Original firmware table, independent of our report and marker.
    table=bytearray(g.memory(st,120))
    assert table[:8]==b'IBI SYST' and u32(table,12)==120
    assert all(u64(table,i)==0 for i in (40,48,56,64,72,80,96)),table.hex()
    crc=u32(table,16)
    table[16:20]=bytes(4)
    assert crc==zlib.crc32(table)
    b=g.memory(p,256)
    assert struct.unpack_from('<8sIIQQQ',b)==(b'PZBOOT01',1,96,0,0,p+256)
    length,key,stride,version,count=struct.unpack_from('<QQQII',b,40)
    assert 0<length<=65536 and 40<=stride<=4096 and stride%8==0
    assert version==1 and count*stride==length
    assert struct.unpack_from('<5Q',b,72)==(0,0,12,p,attempts)
    assert u64(b,112)==(INVALID if attempts>1 else 0)
    phase,stack,flags,cr3,heartbeat=struct.unpack_from('<5Q',b,128)
    assert phase==2 and stack==r['RSP'] and not flags&0x600 and r['CR3']==cr3
    raw=g.memory(p+256,length)
    if previous is not None:assert raw==previous
    spans=[]
    for off in range(0,length,stride):
        kind,lo,virt,pages=struct.unpack_from('<I4xQQQ',raw,off)
        hi=lo+4096*pages
        assert lo%4096==virt%4096==0 and lo<hi<=MASK
        spans.append((lo,hi,kind,pages))
    spans.sort()
    assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
    usable=[s for s in spans if s[2]==7]
    assert usable and all(hi<=base or lo>=base+u32(EFI,PE+56) for lo,hi,_,_ in usable)
    for addr in (entry,p,p+256,p+0x11000,stack-1):
        assert any(lo<=addr<hi and kind in (1,2) for lo,hi,kind,_ in spans)
    expected=(b'PZMEM001',1,count,sum(s[3] for s in spans),sum(s[3] for s in usable),
              spans[-1][1],usable[0][0],len(usable),0)
    assert struct.unpack_from('<8sII6Q',b,192)==expected
    print(f'  RIP={r["RIP"]:#x} RSP={stack:#x} CPL=0 IF=0 boot_services=NULL crc=OK map={count}x{stride} key={key:#x} conventional_pages={expected[4]}')
    print('  map SHA256',digest(raw))
    return heartbeat,raw

def exercise(g,p,heartbeat,raw):
    # Stop-and-wait serial link. No advance on denial, including 0x00 at reset.
    preamble=bytearray()
    while select.select([g.rx],[],[],0)[0]:preamble.extend(os.read(g.rx,65536))
    assert preamble.endswith(b'Project Zero R31-B | resident ready | COM1 115200 8N1\r\n'),preamble[-100:]
    g.qmp('cont')
    sequence=acc=denied=0
    delays=[]
    stream=bytes([0,255,1,0])+bytes(range(256))+os.urandom(64)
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
    time.sleep(.04)
    g.qmp('stop')
    m=g.memory(p,256)
    assert u64(m,160)>heartbeat and u64(m,128)==2
    assert struct.unpack_from('<3Q',m,168)==(sequence,acc,denied)
    assert g.memory(p+256,len(raw))==raw
    q=g.memory(p+0x11000,0x490)
    assert struct.unpack_from('<8sIIQQ',q)==(b'PZOSQ001',32,0,sequence+1,0)
    assert q[32:1056]==bytes(1024) and q[0x470:]==ack
    assert base_poll(g,p) and g.log.stat().st_size==32 and not select.select([g.rx],[],[],0)[0]
    print(f'  ACKs={len(stream)} accepted={sequence} denied={denied} heartbeat={heartbeat}->{u64(m,160)} queue=empty')
    print(f'  serial host roundtrip ms median={statistics.median(delays):.3f} p95={sorted(delays)[int(.95*len(delays))]:.3f}')
    print('  challenge suffix',stream[-64:].hex(),'last ack',ack.hex())

def base_poll(g,p):
    r=g.regs()
    return r['RSP']==p+0x22000 and POLL<=r['RIP']-(p-DATA)<END and r['CPL']==0

def run(ram,inject=None):
    print('RAM MiB',ram,'invalid keys injected',inject if inject is not None else 'none (no debugger)')
    with contextlib.closing(Guest(ram,inject is not None)) as g:
        previous=probe(g,inject) if inject is not None else None
        magic,p,st,entry=g.wait()
        ms=(time.perf_counter()-g.start)*1000
        time.sleep(.04)
        g.qmp('stop')
        if inject==4:
            assert (magic,p,st)==(b'PZFAIL02',INVALID,4)
            m=g.memory(entry,256)
            assert (u64(m,72),u64(m,104),u64(m,128))==(INVALID,4,MASK)
            assert u64(m,160)==0 and u64(m,168)==0 and u64(m,88)==5
            assert g.regs()['HLT']==1 and g.log.stat().st_size==32
            print('  PASS terminal refusal after four firmware rejections, CPU halted, zero resident work')
            return
        assert magic==b'PZLIVE02',(magic,p,st,entry)
        beat,raw=snapshot(g,p,st,entry,previous,(inject or 0)+1)
        exercise(g,p,beat,raw)
        if inject is None:print(f'  process launch to resident marker {ms:.1f} ms')
        print('  PASS boot, handoff and continued execution')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    print(subprocess.check_output([QEMU,'-version'],text=True).splitlines()[0])
    for name,b in [('OVMF_CODE',CODE.read_bytes()),('OVMF_VARS',VARS.read_bytes()),('disk',IMG),('EFI',EFI)]:
        print(name,'SHA256',digest(b))
    run(256)
    run(512)
    run(256,0)
    run(256,1)
    run(256,4)
