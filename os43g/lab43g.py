"""Disposable signed Q35 fixtures. The guest alone writes the replacement."""
import native43g as code
import lab43e as old
from lab43e import lab,sec,platform,Path,sha,tempfile,contextlib,patch,subprocess,time
import os

def ticket(state,grant=None):
    with lab.lab42.tpm_lab.wire(state,False) as s:
        s.settimeout(8)
        def send(packet):
            s.sendall(packet)
            buf=s.recv(512)
            while len(buf)<10 or len(buf)<int.from_bytes(buf[2:6],'big'):
                extra=s.recv(512)
                assert extra
                buf+=extra
            assert buf[6:10]==bytes(4),buf.hex()
            return buf
        send(bytes.fromhex('80010000000c000001440000'))
        if grant is not None:
            send(code.DEFINE)
            result=send(code.EXTEND+grant)
            assert result==code.ACK,result.hex()
        pub=send(code.PUBLIC)
        assert pub==code.EXPECTED_PUBLIC,pub.hex()
        result=send(code.READ)
        assert len(result)==53 and result[:16]==code.HEADER and result[48:]==code.TRAILER
        send(bytes.fromhex('80010000000c000001450000'))
        return result[16:48]

@contextlib.contextmanager
def hardware(eui,slot=11,nsid=1,readonly=True):
    real=subprocess.Popen
    def connect(args,**kw):
        if '-machine' in args:
            args=list(args)
            pos=next(i for i,v in enumerate(args) if v.startswith('virtio-blk-pci,drive=release,'))
            boot=args[pos].split('bootindex=')[1]
            args[pos]=f'nvme,id=replacement,serial=PZ43G-LAB,addr={slot:x},max_ioqpairs=4'
            args+=['-device',f'nvme-ns,bus=replacement,drive=release,nsid={nsid},eui64={eui},bootindex={boot}']
            for i,v in enumerate(args):
                if v.startswith('virtio-blk-pci,drive=rescue,'):args[i]=v+',addr=0c'
                if 'id=rescue,' in v and readonly:args[i]=v+',readonly=on'
        return real(args,**kw)
    with patch.object(subprocess,'Popen',connect):yield

class Machine(old.Machine):
    def bind(self,eui):
        self.eui=eui
        self.info=code.policy(self.pair,self.pin,self.primary,self.catalog,eui)
        print('POLICY',eui,*[self.info[n].hex() for n in ('grant','ready','bound','spent')],flush=True)
    def blank(self):
        with self.disk.open('wb') as f:f.truncate(67108864)
    def audit_state(self,name,expected,archive=None):
        self.audit(expected,archive)
        actual=ticket(self.state)
        assert actual==self.info[name],(name,actual.hex())
        print('NV',name,actual.hex(),flush=True)
    def run(self,expected,events,spare=True,launch=False):
        try:
            with hardware(self.eui):
                if not spare:
                    result=self.boot(False,expected,[],launch,False)
                else:
                    start=time.monotonic()
                    with self.attach(),lab.vm(self.path,1,self.raw,secure=True) as g:
                        x=lab.Build(g,*lab.boot(g,self.path,0),self.ps,self.srv)
                        elapsed=time.monotonic()-start
                        counts=lab.counters(g,'release')
                        print('BOOT 1 seconds',round(elapsed,4),'release',counts,'events',receipts(self),flush=True)
                        assert counts[0]==expected and not counts[3]
                        for dev in ('spare','rescue'):assert not lab.counters(g,dev)[0]
                        assert b'PZ43:SECURE' in lab.serial(self.path)
                        lab.private(x)
                        result=x.frame()
                        x.stop()
                        assert g.disk.read_bytes()==self.raw
                    self.audit(self.original)
                    print('FRAME',result,flush=True)
        finally:
            print('SERIAL',lab.serial(self.path).split(b'PZREL:BEGIN')[-1][:600],flush=True)
        assert receipts(self)==events,(receipts(self),events)
        assert ticket(self.state)==self.info['spent']
        print('PASS matching full disk and spent authorization',flush=True)
        return result

def receipts(m):
    return [s[6:].decode() for s in lab.serial(m.path).splitlines() if s.startswith(b'PZ43G:')]

@contextlib.contextmanager
def fixture(path,authorize=True):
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
            raw,img,_=lab.init(path,1,mod,ps,srv,sign)
            primary=signed[1]
            pair=(path/'release.img').read_bytes()[51200016:51200032]
            pin=lab.digest(lab.initial(img))
            body,_=code.selector(pair,pin,primary,lab.Oracle(raw).digest(),eui)
            spare=sign(body)
        assert not t.exists() and len(signed)==3
        (path/'vars.fd').write_bytes(variables)
        (path/'spare.img').write_bytes(code.media.make(spare))
        print('SIGNED',len(primary),sha(primary),len(spare),sha(spare),'pin',pin.hex(),flush=True)
        m=Machine(path,1,ps,srv,raw,img,primary,pair,pin)
        m.bind(eui)
        if authorize:assert ticket(m.state,m.info['grant'])==m.info['ready']
        m.blank()
        assert not any(m.disk.read_bytes())
        print('BLANK',sha(m.disk.read_bytes()),'key removed and three signatures verified',flush=True)
        yield m

NAMES=[name.upper() for name,_,_ in code.PLAN]
FULL=['TRUSTED','BLANK','STAGE','BOUND',*NAMES,'COMPARED','SPENT','PUBLISH','VERIFIED']
TOTAL=sum(n*512 for _,_,n in code.PLAN)+1024

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:
        frame=m.run(TOTAL,FULL)
        assert m.run(0,[],False,True)==frame
        print('PASS independent cold boot from replacement NVMe')
