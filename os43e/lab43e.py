"""External provisioning of private, disposable signed Q35 fixtures."""
import native43e as code
from lab43d import lab,platform
from secure43 import sec
from pathlib import Path
import contextlib,hashlib,subprocess,tempfile,time
from unittest.mock import patch

def sha(b):return hashlib.sha256(b).hexdigest()

@contextlib.contextmanager
def fixture(path,n=1,alternate=False):
    mod,ps=lab.packages()
    with lab.Service() as srv:
        signed=[]
        with tempfile.TemporaryDirectory() as td:
            tmp=Path(td)
            _,key,cert=sec.keypair(tmp)
            variables=sec.enrolled(tmp,cert)
            def sign(data):
                (tmp/'out.efi').unlink(missing_ok=True)
                signed.append(sec.sign_pe(data,tmp,key,cert))
                subprocess.run([str(sec.TOOLS/'sbverify'),'--cert',str(cert),str(tmp/'out.efi')],
                               check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                return signed[-1]
            raw,img,_=lab.init(path,n,mod,ps,srv,sign)
            assert len(signed)==2 and signed[0]==img
            primary=signed[1]
            disk=(path/'release.img').read_bytes()
            pair=disk[code.media.ID*512+16:code.media.ID*512+32]
            pin=lab.digest(lab.initial(img))
            body,_=code.selector(pair,pin,primary)
            spare=sign(body)
            if alternate:
                other=bytes([pin[0]^1])+pin[1:]
                alt=sign(code.previous.selector(pair,other)[0])
                mismatch=sign(code.selector(pair,other,alt)[0])
                (path/'alternate.img').write_bytes(code.media.make(mismatch))
                print('ALTERNATE',other.hex(),sha(mismatch),flush=True)
        assert not tmp.exists()
        print('PASS sbverify resident primary spare, disposable key removed',flush=True)
        (path/'vars.fd').write_bytes(variables)
        (path/'spare.img').write_bytes(code.media.make(spare))
        print('SIGNED',len(primary),sha(primary),len(spare),sha(spare),'pin',pin.hex(),flush=True)
        yield Machine(path,n,ps,srv,raw,img,primary,pair,pin)

class Machine:
    def __init__(self,path,n,ps,srv,raw,img,primary,pair,pin):
        self.path,self.n,self.ps,self.srv,self.raw=path,n,ps,srv,raw
        self.disk=path/'release.img'
        self.archive=path/'rescue.img'
        self.state=str(path/'tpm')
        self.first=lab.initial(img)
        self.anchor=lab.anchor42(self.first)
        self.catalog=lab.Oracle(raw).digest()
        self.original=self.disk.read_bytes()
        self.copy=self.archive.read_bytes()
        self.spare=sha((path/'spare.img').read_bytes())
        self.primary=primary
        self.pair,self.pin=pair,pin
        self.spans,_=code.layout(pair,pin,primary)
        self.file=self.spans[0][1]*512
        self.length=self.spans[0][2]*512
        self.total=sum(x[2]*512 for x in self.spans)
        assert self.original[self.file:self.file+len(primary)]==primary
        print('BASE',sha(self.original),sha(self.copy),self.anchor.hex(),self.catalog.hex(),flush=True)

    def damage(self,kind,bank=False):
        data=bytearray(self.original)
        if kind=='blank':
            data[code.FIRST*512:(code.media.END+1)*512]=bytes((code.media.END+1-code.FIRST)*512)
        elif kind=='file':data[self.file:self.file+self.length]=bytes(self.length)
        elif kind=='changed':data[self.file+1024]^=1
        else:assert kind=='clean'
        if bank:
            off=lab.bank_offset(0)
            data[off:off+lab.abi.BANK]=bytes(lab.abi.BANK)
        self.disk.write_bytes(data)
        return bytes(data)

    def audit(self,expected,archive=None):
        assert self.disk.read_bytes()==expected
        assert self.archive.read_bytes()==(self.copy if archive is None else archive)
        assert sha((self.path/'spare.img').read_bytes())==self.spare
        assert lab.enroll(self.state)==self.anchor and lab.m.nv(self.state)==self.catalog
        print('AUDIT',sha(expected),sha(self.archive.read_bytes()),self.anchor.hex(),self.catalog.hex(),flush=True)

    @contextlib.contextmanager
    def attach(self):
        real=subprocess.Popen
        def connect(args,**kw):
            if '-machine' in args:
                args=[s.replace('bootindex=2','bootindex=3').replace('bootindex=1','bootindex=2') for s in args]
                args+=['-drive','format=raw,if=none,id=spare,readonly=on,file='+str(self.path/'spare.img'),
                       '-device','virtio-blk-pci,drive=spare,bootindex=1']
            return real(args,**kw)
        with patch.object(subprocess,'Popen',connect):yield

    def boot(self,spare,expected,events,launch=False,mirror=True):
        start=time.monotonic()
        with self.attach() if spare else contextlib.nullcontext(),lab.vm(self.path,self.n,self.raw,secure=True,mirror=mirror) as g:
            x=lab.Build(g,*lab.boot(g,self.path,0),self.ps,self.srv)
            elapsed=time.monotonic()-start
            serial=lab.serial(self.path)
            receipts=[line[6:].decode() for line in serial.splitlines() if line.startswith(b'PZ43E:')]
            assert receipts==events,(receipts,events,serial[-300:])
            assert b'PZ43:SECURE' in serial
            assert (b'PZ43:RESTORED' in serial)==(expected>=lab.abi.BANK)
            counts=lab.counters(g,'release')
            print('BOOT',int(spare),'seconds',round(elapsed,4),'release',counts,'events',receipts,flush=True)
            assert counts[0]==expected and not counts[3]
            assert (b'PZ43:DEGRADED' in serial)==(not mirror)
            if mirror:assert not lab.counters(g,'rescue')[0]
            else:assert 'rescue' not in {b.get('device') for b in g.qmp('query-blockstats')}
            if spare:assert not lab.counters(g,'spare')[0]
            else:assert 'spare' not in {b.get('device') for b in g.qmp('query-blockstats')}
            lab.private(x)
            frame=x.frame()
            if launch:
                x.refused('f5');x.refused('f6')
                x.launch(2,1);lab.private(x,True);x.frame()
                print('PASS signed install refused and Goals live',flush=True)
            x.stop()
            assert g.disk.read_bytes()==self.raw
        self.audit(self.original)
        print('FRAME',frame,flush=True)
        return frame

def events(*names):
    return ['SOURCE','ADMITTED',*[s.upper() for s in names],'VERIFIED']
