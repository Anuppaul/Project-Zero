"""Delay a real NVMe read completion after mount. Observe queue quarantine and reset."""
import threading,socket
from lab43m import *
from volatile43 import Cache
class Hold:
    def __init__(self):
        self.enabled=threading.Event()
        self.held=threading.Event()
        self.release=threading.Event()
        self.delivered=threading.Event()
    def intercept(self,listener,accept):
        def wrapped(sock):
            conn,addr=accept(sock)
            if sock is not listener.listener:return conn,addr
            parent=self
            class Relay:
                def __enter__(self):return self
                def __exit__(self,*a):conn.close()
                def __getattr__(self,k):return getattr(conn,k)
                def sendall(self,data):
                    if parent.enabled.is_set() and len(data)==4112:
                        parent.enabled.clear()
                        parent.held.set()
                        assert parent.release.wait(60)
                        conn.sendall(data)
                        parent.delivered.set()
                    else:conn.sendall(data)
            return Relay(),addr
        return wrapped

def test(m):
    o=Model(m)
    o.execute('format')
    o.execute('put',b'note',b'persisted')
    hold=Hold()
    cache=Cache(m.disk)
    proc=subprocess.Popen
    def connect(args,**kw):
        if '-machine' in args:
            orig='file='+str(cache.file)
            assert sum(orig in arg for arg in args)==1
            args=[s.replace(orig,'file='+cache.url) for s in args]
        return proc(args,**kw)
    with patch.object(socket.socket,'accept',hold.intercept(cache,socket.socket.accept)),cache,patch.object(subprocess,'Popen',connect),live(m) as x:
        mount(x)
        hold.enabled.set()
        t=time.monotonic()
        try:
            x.direct('ret')
            assert hold.held.wait(3) and x.u(k.STATUS)==2
            before=x.u(k.WAITS),x.u(U+64),x.u(lab.STATE+8)
            x.direct('f10')
            assert ui(x)[0]==3
            x.direct('g')
            assert ui(x)[3]==b'g'
            x.direct('f9')
            after=x.u(k.WAITS),x.u(U+64),x.u(lab.STATE+8)
            assert x.u(k.STATUS)==2 and all(y>v for v,y in zip(before,after))
            print('DELAYED',*before,*after,flush=True)
            settle(x)
            assert ui(x)[0]==2 and ui(x)[2].startswith(b'Storage error')
            assert hold.held.is_set() and not x.u(j.MOUNT)
            assert x.u(j.D+192)==0x80000009
            print('QUARANTINE',hex(x.u(j.D+192)),round(time.monotonic()-t,4),flush=True)
        finally:hold.release.set()
        assert hold.delivered.wait(4)
        press(x,'v',mode=12,note=b'Mounted')
        assert x.u(j.D+192)==9
        visible(x,o)
        assert press(x,'ret',mode=14)[3]==b'persisted'
        assert cache.stats()==(0,0,0) and not lab.counters(x.g,'replica')[0]
    o.check()
    print('PASS delayed NVMe completion, timeout, no publication, in-session controller reset and reread')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),147457) as m:test(m)
