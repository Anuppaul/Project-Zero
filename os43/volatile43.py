"""External volatile device emulation. One local NBD connection per disposable VM."""
from power43 import *
import socket,threading

class Cache:
    # Only an acknowledged FLUSH makes writes survive a cut. The backend
    # knows nothing about Zero OS, record locations or publication decisions.
    def __init__(self,file):
        self.file=file
        self.ram=bytearray(file.read_bytes())
        self.dirty=self.writes=self.barriers=0
        self.error=None
        self.stop_at=0
        self.fail_flush=False
        self.failed=0
        self.hit=threading.Event()
        self.resume=threading.Event()
    def serve(self):
        try:
            with self.listener.accept()[0] as conn,conn.makefile('rb') as fp:
                conn.settimeout(90)
                conn.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
                conn.sendall(struct.pack('>8sQQI124x',b'NBDMAGIC',0x420281861253,len(self.ram),5))
                while True:
                    req=fp.read(28)
                    if not req:return
                    magic,op,cookie,off,n=struct.unpack('>IIQQI',req)
                    assert magic==0x25609513 and off+n<=len(self.ram)
                    reply=struct.pack('>IIQ',0x67446698,0,cookie)
                    if op==0:reply+=self.ram[off:off+n]
                    elif op==1:
                        data=fp.read(n)
                        assert len(data)==n
                        self.ram[off:off+n]=data
                        self.writes+=n
                        self.dirty+=n
                        if self.stop_at and self.writes>=self.stop_at:
                            self.hit.set()
                            assert self.resume.wait(15)
                            return
                    elif op==2:return
                    elif op==3:
                        assert off==n==0
                        if self.dirty and self.fail_flush:
                            self.failed+=1
                            conn.sendall(struct.pack('>IIQ',0x67446698,5,cookie))
                            continue
                        if self.dirty:
                            self.file.write_bytes(self.ram)
                            self.barriers+=1
                            self.dirty=0
                    else:raise AssertionError(op)
                    conn.sendall(reply)
        except ConnectionResetError:pass
        except Exception as err:self.error=err
    def __enter__(self):
        self.listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        self.listener.settimeout(60)
        self.listener.bind(('127.0.0.1',0))
        self.url='nbd:127.0.0.1:%d'%self.listener.getsockname()[1]
        self.listener.listen(1)
        self.thread=threading.Thread(target=self.serve,daemon=True)
        self.thread.start()
        return self
    def __exit__(self,typ,*args):
        self.resume.set()
        self.thread.join(5)
        self.listener.close()
        if self.error:raise self.error
        assert not self.thread.is_alive()
    def stats(self):return self.writes,self.barriers,self.dirty

@contextlib.contextmanager
def cached(path,raw,secure=False,stop_at=0,fail_flush=False):
    real=subprocess.Popen
    with Cache(path/'release.img') as primary,Cache(path/'rescue.img') as mirror:
        primary.stop_at=stop_at
        primary.fail_flush=fail_flush
        def connect(args,**kw):
            if '-machine' in args:
                for cache in (primary,mirror):
                    orig='file='+str(cache.file)
                    assert sum(orig in arg for arg in args)==1
                    args=[s.replace(orig,'file='+cache.url) for s in args]
            return real(args,**kw)
        with patch.object(v,'Guest',Observed),patch.object(subprocess,'Popen',connect),vm(path,1,raw,secure=secure) as g:
            yield g,primary,mirror

def trials(path,secure):
    mod,ps=packages()
    with Service() as s:
        if secure:
            from secure43 import sec
            with tempfile.TemporaryDirectory() as tmp:
                tmp=Path(tmp)
                _,key,cert=sec.keypair(tmp)
                variables=sec.enrolled(tmp,cert)
                def sign(img):
                    (tmp/'out.efi').unlink(missing_ok=True)
                    return sec.sign_pe(img,tmp,key,cert)
                raw,img,l=init(path,1,mod,ps,s,sign)
            (path/'vars.fd').write_bytes(variables)
        else:raw,img,l=init(path,1,mod,ps,s)
        disk=path/'release.img'
        seed=disk.read_bytes()
        damage=bytearray(seed)
        damage[bank_offset(0)+2048]^=1
        disk.write_bytes(damage)
        anchor=anchor42(initial(img))
        state=str(path/'tpm')
        label='Q35' if secure else 'PC'
        with cached(path,raw,secure,131072) as (g,primary,mirror):
            assert primary.hit.wait(65) and b'PZ43:REPAIR' in serial(path)
            assert b'PZ43:RESTORED' not in serial(path) and not g.log.read_bytes()
            assert primary.dirty==primary.writes and primary.dirty>=131072 and mirror.writes==0
            assert primary.ram!=damage
            cut(g)
            print('PASS',label,'cut inside repair, lost volatile bytes',primary.dirty,flush=True)
        assert disk.read_bytes()==damage and enroll(state)==anchor
        for i in range(2):
            with cached(path,raw,secure) as (g,primary,mirror):
                deadline=time.monotonic()+75
                # No VM stop, debugger read or orderly exit before measuring.
                while not g.log.read_bytes().startswith(b'PZLIVE02'):
                    assert time.monotonic()<deadline and b'PZREL:FAIL' not in serial(path)
                    time.sleep(.02)
                observed=primary.stats()
                print(label,'resident entry',i,observed,flush=True)
                assert observed==((abi.BANK,1,0) if i==0 else (0,0,0))
                assert (b'PZ43:RESTORED' in serial(path))==(i==0)
                assert (b'PZ43:SECURE' in serial(path))==secure
                assert primary.ram==seed and mirror.writes==0
                cut(g)
            print(label,'stable after cut',disk.read_bytes()==seed,flush=True)
            assert disk.read_bytes()==seed and enroll(state)==anchor
        print('PASS',label,'repair survived cache loss, second boot had no OS writes')
if __name__=='__main__':
    for locked in (False,True):
        with tempfile.TemporaryDirectory() as td,profile():trials(Path(td),locked)
