"""External seed provisioning, read-only TPM and QEMU observation tools."""
import bootstrap42 as seed,boot42,abi42 as abi
from lab41 import *
import hashlib,tpm_lab,sys
from check41 import Screen
HERE=abi.HERE
def digest(data):return hashlib.sha256(data).digest()
def enroll(state,first=None):
    with tpm_lab.wire(state,False) as s:
        s.settimeout(8)
        def send(pkt):
            s.sendall(pkt)
            result=s.recv(512)
            while len(result)<10 or len(result)<int.from_bytes(result[2:6],'big'):
                chunk=s.recv(512);assert chunk;result+=chunk
            assert result[6:10]==bytes(4),result.hex()
            return result
        send(bytes.fromhex('80010000000c000001440000'))
        if first is not None:
            send(bytes.fromhex('80020000002d0000012a40000001000000094000000900000000000000000e01505a42000b0202004200000020'))
            send(abi.EXTEND+digest(first))
        result=send(abi.READ)
        assert len(result)==53
        send(bytes.fromhex('80010000000c000001450000'))
        return result[16:48]
def bank_offset(gen):return (abi.LBA+abi.STEP*(gen&1))*512
def initial(image):
    rec=struct.pack('<8sIII',abi.TAG,0,0,len(image)).ljust(512,b'\0')
    return (rec+image).ljust(abi.BANK,b'\0')
def prepare(path,n,mod,ps,srv):
    state,raw=install(path,n,mod,ps)
    (path/'nv.img').write_bytes(dist.media([ps[k] for k in dist.FILES]))
    img,labels=seed.image(mod,srv.config,srv.key)
    data=boot42.media.make(boot42.selector(),True)
    data[51200000:51200512]=abi.CLAIM
    first=initial(img)
    pos=bank_offset(0);data[pos:pos+abi.BANK]=first
    assert not any(data[bank_offset(1):bank_offset(1)+abi.BANK])
    (path/'release.img').write_bytes(data)
    shutil.copyfile(v.c.VARS,path/'vars.fd')
    assert enroll(state,first)==digest(bytes(32)+digest(first))
    print('Seed EFI',len(img),'normalized',t.sha(net39.template(img,labels,srv.config,srv.key)),'selector',t.sha(boot42.selector()),flush=True)
    return raw,img,labels

@contextlib.contextmanager
def machine(path,n,raw,svga=True):
    real=subprocess.Popen
    def start(args,**kw):
        if '-machine' in args:
            args=args[:];args.remove('-no-reboot')
            args[args.index('-cpu')+1]+=',+aes,+rdrand'
            args[args.index('-netdev')+1]='user,id=pznet0,ipv6=off'
            args[args.index('format=raw,if=ide,index=0,snapshot=on,file=esp.img')]='format=raw,if=ide,index=0,cache=writeback,id=release,file='+str(path/'release.img')
            args[args.index('-serial')+1]='file:'+str(path/'serial.log')
            args[args.index('if=pflash,unit=1,format=raw,file=vars.fd')]='if=pflash,unit=1,format=raw,file='+str(path/'vars.fd')
            if svga:args[args.index('VGA,romfile=')]='vmware-svga,romfile='
        return real(args,**kw)
    with patch.object(subprocess,'Popen',start),patch.object(v.c,'IMG',b''),m.attach(str(path/'tpm')),t.guest(n), \
         equipment(path,'uns'),contextlib.closing(v.Guest(256,False,initial=raw)) as g:
        yield g
def boot(g,path,idx,generation=None):
    deadline=time.monotonic()+75
    while g.log.stat().st_size<(idx+1)*32:
        if b'PZREL:FAIL' in (path/'serial.log').read_bytes() or time.monotonic()>deadline:
            raise RuntimeError(('boot failure',(path/'serial.log').read_bytes()[-200:],g.regs().get('RIP')))
        time.sleep(.025)
    magic,p,_,entry=struct.unpack_from('<8sQQQ',g.log.read_bytes(),32*idx)
    assert magic==b'PZLIVE02'
    base=entry-4096
    if generation is None:generation=idx
    with (path/'release.img').open('rb') as src:
        src.seek(bank_offset(generation));slot=src.read(abi.BANK)
    tag,gen,ident,length=struct.unpack_from('<8sIII',slot)
    assert tag==abi.TAG and gen==generation and 1024<=length<=len(slot)-512
    v.c.EFI=slot[512:512+length]
    header=bytearray(v.c.EFI[:1024])
    struct.pack_into('<Q',header,176,base)
    assert g.memory(base,1024)==header
    with patch.object(b,'SIZE',abi.END):er,size,hs,sections=b.pe()
    assert base+sections['.data'][1]==p
    for name in ('.text','.rdata'):
        vs,va,rs,off,_=sections[name]
        assert g.memory(base+va,vs)==v.c.EFI[off:off+vs],name
    bounds=v.c.poll_bounds(base,sections)
    old.ready(g,p,bounds,lambda:b.q(g,p,STATE+8)>=1 and b.q(g,p,M+72) and b.q(g,p,D+8)>=10 and not b.q(g,p,STATE) and not b.q(g,p,LIVE+24))
    print('PZLIVE02 boot',idx,'base',hex(base),'state',hex(p),'frames',b.q(g,p,STATE+8),flush=True)
    return p,bounds
