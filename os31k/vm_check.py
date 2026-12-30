"""Independent actual QEMU/OVMF R31-K integration oracle."""
from pathlib import Path
import sys,struct,contextlib,time,gzip,hashlib,select,os,statistics,re,subprocess,importlib.util
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r31c_vm',HERE.parent/'os31c/vm_check.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
sys.path.insert(0,str(HERE.parent/'os31d'))
import exception_check
sys.path.insert(0,str(HERE.parent/'os31f'))
sys.path.insert(0,str(HERE.parent/'os31g'))
sys.path.insert(0,str(HERE.parent/'os31h'))
sys.path.insert(0,str(HERE.parent/'os31i'))
sys.path.insert(0,str(HERE.parent/'os31j'))
sys.path.insert(0,str(HERE))
import space_check,ipc_check
import discovery_check,fixture
import tempfile,shutil,json,socket
P=4096
D=0x134100
READY=b'Project Zero R31-K | resident ready | COM1 115200 8N1\r\n'

def initialize():
    c.EFI=(HERE/'BOOTX64.EFI').read_bytes()
    c.IMG=gzip.decompress((HERE/'project-zero-r31k.img.gz').read_bytes())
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
    assert sections['.data'][0]==0x38d000
    return c.u32(raw,opt+16),c.u32(raw,opt+56),c.u32(raw,opt+60),sections

def pause_poll(g,p,bounds):
    for attempt in range(400):
        g.qmp('stop')
        r=g.regs()
        if r['RSP']==p+0x22000 and bounds[0]<=r['RIP']<bounds[1]:
            assert r['R15']==p and r['CR3']==p+c.PML4 and r['RFL']&0x600==0x200
            return r
        g.qmp('cont');time.sleep(.001+(attempt%11)*.0003)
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

def walk_page_tables(g,p,cr3,lfb):
    PML4,ARENA_PT,ADDR,NX,PTE_P,PTE_US,PTE_PS,PTE_RW=(c.PML4,c.ARENA_PT,c.ADDR,c.NX,c.PTE_P,c.PTE_US,c.PTE_PS,c.PTE_RW)
    # Read the complete declared page-table pool in one physical dump. Traverse
    # following memory-resident entries, not the image's report of mapped pages.
    pool=g.memory(p+PML4,12*P)
    extra=p+0x372000
    extra_table=g.memory(extra,P)
    allowed=set(range(p+PML4,p+ARENA_PT+P,P))|{extra}
    def raw_table(addr):
        return extra_table if addr==extra else pool[addr-(p+PML4):addr-(p+PML4)+P]
    assert cr3==p+PML4
    used=set()
    leaves={}
    phys=[]
    # Accessed and dirty bits are hardware-modifiable. Bits other than
    # P/RW/A/D/NX + physical address are not needed by this profile.
    admitted=ADDR|NX|0x7b
    def visit(addr,level,prefix,rw,execute,user):
        assert addr in allowed and addr not in used,(hex(addr),level)
        used.add(addr)
        values=struct.unpack('<512Q',raw_table(addr))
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
                assert not ent&0x18
                visit(child,level-1,va,R,X,U)
            else:
                assert child+P<=g.ram*1024**2 or lfb and lfb<=child<lfb+300*P,hex(child)
                assert ent&0x18==(0x18 if lfb and lfb<=child<lfb+300*P else 0),(hex(va),hex(ent))
                assert va not in leaves and not (R and X) and not U,(hex(va),hex(ent))
                leaves[va]=(child,R,X)
                phys.append(child)
    visit(cr3,4,0,True,True,True)
    assert len(phys)==len(set(phys)),'physical page alias in leaf set'
    # Even unreferenced table slots must be pristine zeros.
    for addr in allowed-used:
        assert raw_table(addr)==bytes(P),hex(addr)
    return leaves,used,pool

def framebuffer(g,p):
    magic,*row=struct.unpack('<8s15Q',g.memory(p+0x1a6000,128))
    assert magic==b'PZDIS001',(magic,row)
    state,bdf,lfb,w,h,bpp,pitch,size,presents,bytes_copied,result,ident,enable,pages,denied=row
    if g.vga!='std':
        assert state==0 and pages==0 and presents==0,(g.vga,row)
        return 0
    assert state==1 and (w,h,bpp,pitch,size,pages)==(640,480,32,2560,1228800,300),row
    assert presents>=1 and bytes_copied==presents*size and result==0,row
    devices=[dev for bus in g.qmp('query-pci') for dev in bus['devices'] if dev['id']['device']==0x1111 and dev['id']['vendor']==0x1234]
    assert len(devices)==1,devices
    region=next(r for r in devices[0]['regions'] if r['bar']==0)
    assert region['address']==lfb and region['size']>=size,region
    assert bdf==0x80000000|(devices[0]['bus']<<16)|(devices[0]['slot']<<11)|(devices[0]['function']<<8)
    return lfb

def capture(g,p,base,sections,size,hs):
    bounds=c.poll_bounds(base,sections);regs=pause_poll(g,p,bounds)
    assert regs['CPL']==0 and regs['CR0']&0x80010009==0x80010001 and regs['EFER']&0xd00==0xd00
    b=g.memory(p,256)
    assert struct.unpack_from('<8sIIQQQ',b)==(b'PZBOOT01',1,96,0,0,p+256)
    length,key,stride,version,count=struct.unpack_from('<QQQII',b,40)
    assert version==1 and count*stride==length and length<=65536 and stride>=40
    assert c.u64(b,128)==2 and c.u64(b,136)==p+0x22000
    raw=g.memory(p+256,length);rows=c.memory_oracle(raw,stride)
    header=bytearray(c.EFI[:hs]);struct.pack_into('<Q',header,c.u32(c.EFI,60)+48,base)
    assert g.memory(base,hs)==header
    for name in ('.text','.rdata'):
        vs,va,rs,off,_=sections[name]
        assert g.memory(base+va,min(vs,rs))==c.EFI[off:off+min(vs,rs)]
    d=c.diagnostic(g,p);assert d['observed']==12 and d['fill']==d['drain']==510
    c.allocator(g,p,base,size,rows,d)
    lfb=framebuffer(g,p)
    leaves,used,pool=walk_page_tables(g,p,regs['CR3'],lfb)
    expected=c.expected_map(base,sections,p,d)
    for off in (0x135000,0x13a000,0x13f000,0x144000,0x149000,0x2dc000,0x35d000):del expected[p+off]
    for off in (0x131000,0x132000):expected[p+off]=(p+off,False,False)
    if lfb:
        expected.update({lfb+i*P:(lfb+i*P,True,False) for i in range(300)})
    assert leaves==expected
    print(f'PASS {g.ram}MiB: {len(leaves)} exact supervisor leaves, 9 kernel guards, no W+X')
    descriptors(g,p,base,sections)
    exception_check.verify(g,p,base,c.EFI)
    space_check.check(g,p,base,sections,c.EFI,lfb)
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
    def __init__(self,ram=256,debug=False,kind='normal',initial=None,nic='ne2k',vga='std'):
        from unittest.mock import patch
        fds=[];real=subprocess.Popen;self.before=None;self.net=None;self.nets=[];self.nic=nic;self.vga=vga;child=[]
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
            if nic not in ('ne2k','absent','ambiguous','unsupported','wrong_mac'):raise ValueError(nic)
            for i in range(0 if nic=='absent' else 2 if nic=='ambiguous' else 1):
                host,guest=socket.socketpair(socket.AF_UNIX,socket.SOCK_STREAM)
                host.settimeout(5);self.nets.append(host);child.append(guest)
                model='rtl8139' if nic=='unsupported' else 'ne2k_pci'
                mac=f'52:54:00:31:09:{(0x11 if nic=="wrong_mac" else i+1):02x}'
                args+=['-netdev',f'socket,id=pznet{i},fd={guest.fileno()}','-device',f'{model},netdev=pznet{i},mac={mac},romfile=']
            self.net=self.nets[0] if self.nets else None
            if vga=='std':args+=['-device','VGA,romfile=']
            elif vga=='ambiguous':args+=['-device','VGA,romfile=','-device','secondary-vga,romfile=']
            elif vga=='unsupported':args+=['-device','virtio-vga,romfile=']
            elif vga!='absent':raise ValueError(vga)
            kw['pass_fds']=tuple(kw.get('pass_fds',()))+tuple(s.fileno() for s in child)
            fds.extend(c.channel(str(path/'qtest')))
            try:return real(args+['-qtest','pipe:qtest','-qtest-log','none'],**kw)
            finally:
                for s in child:s.close()
        try:
            with patch.object(subprocess,'Popen',launch):super().__init__(ram,debug)
        except BaseException:
            for fd in fds:os.close(fd)
            for s in self.nets:s.close()
            raise
        self.qtx,self.qrx=fds;self.fds.extend(fds)
    def release(self):
        for s in self.nets:s.close()
        super().release()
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

