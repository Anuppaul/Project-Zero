"""Two independent NBD response gates behind real QEMU NVMe namespaces."""
import threading,socket
from lab43u import *
from volatile43 import Cache

class Gate(Cache):
    def __init__(self,file,response_size):
        super().__init__(file)
        self.armed=False
        self.length=response_size
        self.held=threading.Event()
        self.release=threading.Event()
    def relay(self,conn):
        gate=self
        class Endpoint:
            def __enter__(self):return self
            def __exit__(self,*exc):conn.close()
            def __getattr__(self,k):return getattr(conn,k)
            def sendall(self,data):
                if gate.armed and len(data)==gate.length:
                    gate.armed=False
                    gate.held.set()
                    assert gate.release.wait(300)
                conn.sendall(data)
        return Endpoint()

def queue(x,qid,op,ns,lba):
    base=x.p+k.CONTROLLERS[int(op==1)]
    tail,head,phase,cid=struct.unpack('<4I',x.g.memory(base+0x200+qid*16,16))
    assert tail==(head+1)%16
    entry=x.g.memory(base+0x5000+qid*8192+64*head,64)
    assert (entry[0],struct.unpack_from('<H',entry,2)[0],struct.unpack_from('<I',entry,4)[0])==(op,cid&65535,ns)
    dma=struct.unpack_from('<Q',entry,24)[0]-x.p
    assert dma==k.buffer(qid-1)
    assert struct.unpack_from('<QH',entry,40)==(lba,7)
    cq=x.g.memory(base+0x6000+qid*8192+16*head,16)
    assert cq[14]&1!=phase
    print('PENDING',qid,op,ns,lba,dma,head,tail,cid,phase,cq[14]&1,flush=True)

def test(m):
    o=Model(m);o.execute('format');o.execute('put',b'a',b'first');o.execute('put',b'b')
    primary=Gate(m.disk,4112)
    mirror=Gate(m.path/'replica.img',16)
    accept=socket.socket.accept
    def intercept(sock):
        conn,addr=accept(sock)
        for gate in (primary,mirror):
            if sock is getattr(gate,'listener',None):return gate.relay(conn),addr
        return conn,addr
    original=subprocess.Popen
    def launch(args,**kw):
        if '-machine' in args:
            for gate in (primary,mirror):
                old='file='+str(gate.file)
                assert sum(old in s for s in args)==1
                args=[s.replace(old,'file='+gate.url) for s in args]
        return original(args,**kw)
    with patch.object(socket.socket,'accept',intercept),primary,mirror,patch.object(subprocess,'Popen',launch),live(m) as x:
        mount(x)
        press(x,'down','h',*'40960')
        try:
            mirror.armed=True
            x.direct('ret')
            assert mirror.held.wait(3) and x.u(k.ACTIVE)==2
            x.direct('up')
            primary.armed=True
            x.direct('ret')
            assert primary.held.wait(3)
            # Keep QEMU running. Pausing would drain the held backend requests.
            assert x.u(k.ACTIVE)==3 and x.u(k.STATUS)==x.u(k.STATUS+k.STRAND)==2
            queue(x,1,2,1,FIRST+DATA)
            queue(x,2,1,1,8+DATA+16)
            assert (x.u(k.INFLIGHT),x.u(k.OTHER))==(1,2) and x.u(k.TOGETHER)>0
            print("SPLIT",x.u(k.INFLIGHT),x.u(k.OTHER),x.u(k.TOGETHER))
            assert mirror.dirty==4096
            assert x.u(k.ACTIVE)==3 and mirror.held.is_set() and primary.held.is_set()
            primary.release.set()
            settle(x)
            assert ui(x)[3]==b'first' and x.u(k.ACTIVE)==2
            assert not mirror.release.is_set()
            print('INDEPENDENT',ui(x)[3].decode(),x.u(k.ACTIVE),x.u(k.OVERLAP),flush=True)
            x.direct('esc');settle(x)
            x.direct('x')
            assert x.u(k.CANCEL+k.STRAND)==1
        finally:
            primary.release.set();mirror.release.set()
        x.wait(lambda:not x.u(U+0xbf0) and ui(x)[2].startswith(b'Background cancelled'),'cancelled')
        settle(x)
        assert x.u(k.ACTIVE)==0 and x.u(k.RESULT+k.STRAND)==0xffffff83
        assert primary.stats()==mirror.stats()==(4096,1,0)
        visible(x,o)
        print('CANCELLED',*primary.stats(),*mirror.stats(),o.nv.hex())
    o.check()
    with live(m) as x:
        mount(x);visible(x,o)
        assert press(x,'ret')[3]==b'first'
        assert press(x,'esc','down','ret')[3]==b''
    o.check()
    print('PASS simultaneous outstanding commands, reverse completion and cancellation before publication')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),135169) as m:test(m)
