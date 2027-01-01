"""External UEFI issuer, QEMU launcher and record transport. Disposable images only."""
import native43i as b
import lab43h as base
from lab43h import (lab,platform,Path,sec,tempfile,sha,ticket,hardware,patch,contextlib,
                   subprocess,time,maintenance,os,struct,hashlib,zlib)
from contextlib import ExitStack
from native43i import FIRST,DATA,STRIDE,SLOT,MAIL,OPS,LIMIT,H,g

def user_nv(m,grant=None):
    with ExitStack() as stack:
        for k,v in b.NV.items():stack.enter_context(patch.object(g,k,v))
        return ticket(m.state,grant)

@contextlib.contextmanager
def fixture(path,sectors=base.ODD):
    mod,ps=lab.packages()
    eui=0x5254000000000000|int.from_bytes(os.urandom(5),'big')
    with lab.Service() as srv:
        with tempfile.TemporaryDirectory() as td:
            t=Path(td)
            _,key,cert=sec.keypair(t)
            variables=sec.enrolled(t,cert)
            signed=[]
            def sign(data):
                (t/'out.efi').unlink(missing_ok=True)
                signed.append(sec.sign_pe(data,t,key,cert))
                subprocess.run([str(sec.TOOLS/'sbverify'),'--cert',str(cert),str(t/'out.efi')],
                               check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                return signed[-1]
            with H.geometry(sectors):raw,img,_=lab.init(path,1,mod,ps,srv,sign)
            primary=signed[1]
            pair=(path/'release.img').read_bytes()[51200016:51200032]
            pin=lab.digest(lab.initial(img))
            params=(pair,pin,primary,lab.Oracle(raw).digest(),eui,sectors)
            spare=sign(H.selector(*params)[0])
            from components43i import inspect
            unsigned,labels=b.selector(*params,raw)
            service=sign(unsigned)
            code,calls=inspect(service,labels)
            assert inspect(unsigned,labels)==(code,calls)
            print('SERVICE',sectors,len(code),sha(code),len(calls),flush=True)
            profile=b.profile(*params)
        assert not t.exists() and len(signed)==4
        (path/'vars.fd').write_bytes(variables)
        (path/'spare.img').write_bytes(g.media.make(spare))
        print('SIGNATURES',len(raw),len(service),sha(service),'four verified, key removed',flush=True)
        with H.geometry(sectors):m=base.Machine(path,1,ps,srv,raw,img,primary,pair,pin)
        m.bind_size(sectors,eui)
        assert ticket(m.state,m.info['grant'])==m.info['ready']
        m.blank()
        m.frame=m.run(base.TOTAL,base.FULL)
        (path/'spare.img').write_bytes(g.media.make(service))
        m.spare=sha((path/'spare.img').read_bytes())
        with (path/'replica.img').open('xb') as f:
            f.write(profile['role']);f.truncate((sectors-33-FIRST+8)*512)
        m.root=user_nv(m,profile['grant'])
        assert m.root==profile['genesis']
        print('VOLUME',profile['grant'].hex(),m.root.hex(),b.capacity(sectors),flush=True)
        yield m

def mailbox(m,op,gen,name=b'',value=b'',other=b'',size=None,desktop_gen=0):
    head=struct.pack('<8s16sIIQ64s64s',b'PZREQ43I',m.pair,OPS.index(op)+1,
                     len(value) if size is None else size,gen,name,other)
    with (m.path/'mail.img').open('wb') as f:
        f.write(head+struct.pack('<Q',desktop_gen));f.seek(4096);f.write(value);f.truncate(512*MAIL)

def extra(m):
    args=[]
    for dev,pci,boot in [('replica','0c',3),('mail','0e',4)]:
        args+=['-drive',f'if=none,format=raw,id={dev},werror=report,rerror=report,file={m.path}/{dev}.img',
               '-device',f'virtio-blk-pci,drive={dev},addr={pci},bootindex={boot}']
    return args

def events(m):
    return [s[6:].decode() for s in lab.serial(m.path).splitlines() if s.startswith(b'PZ43I:')]

@contextlib.contextmanager
def home_port():
    process=subprocess.Popen
    def move(args,**kw):
        if '-machine' in args:
            args=list(args)
            args[args.index('ide-hd,bus=legacy.1,unit=0,drive=work')]='virtio-blk-pci,drive=work,addr=0f,bootindex=5'
        return process(args,**kw)
    with patch.object(subprocess,'Popen',move):yield

@contextlib.contextmanager
def vm(m,home=False):
    with (home_port() if home else contextlib.nullcontext(),maintenance(),hardware(m.eui),m.attach(),
          lab.vm(m.path,1,m.raw,secure=True,mirror=False,extra=extra(m)) as guest):
        yield guest

def run(m,op,gen,*args,deny=False,**kw):
    mailbox(m,op,gen,*args,**kw)
    before=user_nv(m)
    start=time.monotonic()
    home=op.endswith('-home')
    with vm(m,home) as machine:
        while True:
            serial=lab.serial(m.path)
            if b'PZREL:FAIL' in serial or b'PZ43I:DONE' in serial:break
            assert time.monotonic()-start<90,serial[-350:]
            time.sleep(.025)
        print('GUEST',op,gen,events(m),flush=True)
        assert b'PZ43:SECURE' in serial and (b'PZREL:FAIL' in serial)==deny,serial[-400:]
        if home:
            writes=lab.counters(machine,'work')[0]
            assert not writes or op in ('restore-home','import-home') and not deny
            m.raw=machine.disk.read_bytes()
            print('WORK',writes,sha(m.raw),flush=True)
        elif not deny:
            x=lab.Build(machine,*lab.boot(machine,m.path,0),m.ps,m.srv)
            lab.private(x)
            frame=x.frame()
            assert frame==m.frame,(frame,m.frame)
            x.stop()
        counts=[lab.counters(machine,k)[0] for k in ('release','replica','mail','spare')]
        assert not counts[-1]
        if deny:assert not any(counts)
    root=user_nv(m)
    assert ticket(m.state)==m.info['spent'] and lab.enroll(m.state)==m.anchor and lab.m.nv(m.state)==m.catalog
    assert (root!=before)==(not deny and op in ('format','grow','put','rename','delete','save-home','export-home'))
    print('RESULT',op,gen,'deny' if deny else 'ok',*counts,root.hex(),round(time.monotonic()-start,4),flush=True)
    return counts

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:
        run(m,'format',0)
        run(m,'list',1)
