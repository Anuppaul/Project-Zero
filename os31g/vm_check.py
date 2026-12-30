"""Independent actual QEMU/OVMF R31-G integration oracle."""
from pathlib import Path
import sys,struct,contextlib,time,gzip,hashlib,select,os,statistics,re,subprocess,importlib.util
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r31c_vm',HERE.parent/'os31c/vm_check.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
sys.path.insert(0,str(HERE.parent/'os31d'))
import exception_check
sys.path.insert(0,str(HERE.parent/'os31f'))
sys.path.insert(0,str(HERE))
import space_check,ipc_check
import discovery_check,fixture
import tempfile,shutil,json
P=4096
D=0x134100
READY=b'Project Zero R31-G | resident ready | COM1 115200 8N1\r\n'

def initialize():
    c.EFI=(HERE/'BOOTX64.EFI').read_bytes()
    c.IMG=gzip.decompress((HERE/'project-zero-r31g.img.gz').read_bytes())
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
    assert sections['.data'][0]==0x19c000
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


class Guest(c.Guest):
    """Reuse verified QMP harness with disposable VM media only."""
    def __init__(self,ram=256,debug=False,kind='normal',initial=None):
        from unittest.mock import patch
        fds=[];real=subprocess.Popen;self.before=None
        def launch(args,**kw):
            args=args[:];path=kw['cwd'];self.disk=path/'work.img'
            if kind!='unsupported':
                args[args.index('q35,accel=tcg')]='pc,accel=tcg'
                i=args.index('-drive',args.index('if=pflash,unit=1,format=raw,file=vars.fd')+1)
                assert args[i+2]=='-device' and args[i+3].startswith('virtio-blk-pci')
                args[i:i+4]=['-drive','format=raw,if=ide,index=0,snapshot=on,file=esp.img']
            if kind not in ('absent','unsupported'):
                data=bytearray(fixture.make() if initial is None else initial)
                if kind=='wrong_header':data[0]^=1
                if kind=='wrong_capacity':del data[-512:]
                self.before=bytes(data);self.disk.write_bytes(self.before)
                file='work.img'
                if kind=='write_error':
                    (path/'blkdebug.conf').write_text('[inject-error]\nevent = "write_aio"\nerrno = "5"\nimmediately = "on"\n')
                    file='blkdebug:blkdebug.conf:work.img'
                args+=['-drive',f'format=raw,if=ide,index=2,cache=writeback,file={file},werror=report,rerror=report']
            if kind=='missing_ps2':
                args[args.index('pc,accel=tcg')]='pc,accel=tcg,i8042=off'
            if kind=='missing_uart':
                args[args.index('-serial')+1]='none'
            fds.extend(c.channel(str(path/'qtest')))
            return real(args+['-qtest','pipe:qtest','-qtest-log','none'],**kw)
        try:
            with patch.object(subprocess,'Popen',launch):super().__init__(ram,debug)
        except BaseException:
            for fd in fds:os.close(fd)
            raise
        self.qtx,self.qrx=fds;self.fds.extend(fds)
    def qtest(self,cmd):
        data=(cmd+'\n').encode();assert os.write(self.qtx,data)==len(data)
        reply=bytearray()
        while (ch:=c.readn(self.qrx,1))!=b'\n':reply.extend(ch)
        parts=reply.decode().split();assert parts[0]=='OK',(cmd,reply)
        return int(parts[1],0) if len(parts)==2 else None
    def finished_disk(self):
        self.qmp('quit');assert self.proc.wait(timeout=5)==0
        if self.disk.exists():return self.disk.read_bytes()
        return None

BLOCK=0x195000;CON=0x199000;DISC=0x192000
def key(g,name,down):
    g.qmp('input-send-event',events=[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}}])
    time.sleep(.025)

def run(ram,initial=None):
    import block_check
    with contextlib.closing(Guest(ram,False,initial=initial)) as g:
        m=g.wait();boot_ms=(time.perf_counter()-g.start)*1000
        assert m[:8]==b'PZLIVE02',m
        p,base,sections,bounds,b,raw=ready(g)
        discovery_check.check(g,p);block_data=block_check.check(g,p)
        dev_data=g.memory(p+DISC,0x3000);ipc_data=g.memory(p+0x18c000,0x6000)
        sched=g.memory(p+SCHED,0x2000);old=timer(g,p)
        assert (g.base/'esp.img').read_bytes()==c.IMG
        preamble=bytearray()
        while select.select([g.rx],[],[],0)[0]:preamble.extend(os.read(g.rx,65536))
        assert preamble.endswith(READY)
        init=struct.unpack_from('<8s21Q',g.memory(p+CON,208))
        assert init[:5]==(b'PZCON001',15,0,len(READY),0x60) and init[13:15]==(0x64,4),init
        g.qmp('cont')
        key(g,'a',True);key(g,'a',False)
        seq=acc=denied=0;delays=[];receipts=hashlib.sha256()
        for value in bytes(range(256))*2:
            t=time.perf_counter_ns()
            assert os.write(g.tx,bytes([value]))==1
            ack=c.readn(g.rx,32);delays.append((time.perf_counter_ns()-t)/1e6)
            if value:
                seq+=1;x=acc^value;acc=(((x<<7)|(x>>57))+seq)&c.MASK
            else:denied+=1
            assert struct.unpack('<8sQQQ',ack)==(b'PZACK002',value,seq,acc);receipts.update(ack)
        pause_poll(g,p,bounds);new=timer(g,p)
        data=g.memory(p+CON,3*P);v=struct.unpack_from('<8s21Q',data)
        assert v[:4]==(b'PZCON001',15,512,len(READY)+512*32)
        assert v[4]&0x1e==0 and v[5]==255 and v[6]==0
        assert (v[8:16],v[16:20],v[21])==((2,2,0,0,0,0x64,4,0),(2,2,2,0),2),v
        assert v[20]>0 and not v[7]&1
        ev=struct.pack('<8Q',1,0x1e,0x1e,1,2,0x9e,0x1e,2)
        assert data[P:P+64]==ev and not any(data[P+64:]) and data[176:208]==ev[32:]
        assert not any(data[208:P])
        assert new[0]>old[0] and new[1]>old[1]
        assert g.memory(p+DISC,0x3000)==dev_data and g.memory(p+BLOCK,0x4000)==block_data
        assert g.memory(p+SCHED,0x2000)==sched and g.memory(p+0x18c000,0x6000)==ipc_data
        m=g.memory(p,256);assert struct.unpack_from('<3Q',m,168)==(seq,acc,denied)
        assert g.memory(p+256,len(raw))==raw and g.log.stat().st_size==32
        assert sum(x[0]==0x20 for root in [p+c.PML4]+[p+ROOTS+i*STEP for i in range(10)] for x in events(g,root))==new[0]
        assert (g.base/'esp.img').read_bytes()==c.IMG
        expected=fixture.expected_written(g.before)
        assert g.disk.read_bytes()==expected and g.finished_disk()==expected
        assert (g.base/'esp.img').read_bytes()==c.IMG
        print(f'PASS {ram}MiB continued service: two real keyboard events delivered, 512 exact COM1 ACKs, all protected device/IPC/scheduler records retained, persisted disk after exit, boot disk untouched')
        print(f'  boot-to-ready host wall {boot_ms:.1f} ms, serial RTT median {statistics.median(delays):.3f} ms p95 {sorted(delays)[int(.95*len(delays))]:.3f} ms; ACK SHA256 {receipts.hexdigest()}')

def refused_console(kind):
    import block_check
    with contextlib.closing(Guest(256,kind=kind)) as g:
        m=g.wait()
        magic,code,attempts,p=struct.unpack('<8sQQQ',m)
        assert (magic,code,attempts)==(b'PZFAIL02',0x8000000000000015,1)
        time.sleep(.02);g.qmp('stop')
        r=g.regs();assert r['HLT']==1 and r['CPL']==0 and not r['RFL']&0x200 and r['CR3']==p+c.PML4
        discovery_check.check(g,p);block_check.check(g,p)
        raw=g.memory(p+CON,3*P)
        state=struct.unpack_from('<8s21Q',raw)
        if kind=='missing_ps2':
            assert state==(b'PZCON001',3,0,0,96,0,0,255,0,0,0,1,0,0,0,0,0,0,0,0,0,0),state
        else:
            assert state==(b'PZCON001',0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0),state
        assert not any(raw[176:])
        assert (g.base/'esp.img').read_bytes()==c.IMG
        assert g.finished_disk()==fixture.expected_written(g.before)
        print(f'PASS actual {kind}: native console admission refused, no TX/RX/events, error receipt exact, CPL0 halted; prior admitted block writes verified, boot disk unchanged')

if __name__=='__main__':
    initialize();run(256);run(512,fixture.expected_written())
    refused_console('missing_ps2');refused_console('missing_uart')
