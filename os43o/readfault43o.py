"""Return NBD EIO for a known nonempty read, then verify the native retry."""
import socket
from primary43o import *
from volatile43 import Cache

def test(m):
    o=Model(m);o.execute('format')
    o.execute('put',b'one',b'alpha')
    proc=subprocess.Popen
    accept=socket.socket.accept
    cache=Cache(m.disk)
    class Endpoint:
        armed=False
        failed=0
        def __init__(self,conn):self.conn=conn
        def __enter__(self):return self
        def __exit__(self,*exc):self.conn.close()
        def __getattr__(self,k):return getattr(self.conn,k)
        def sendall(self,data):
            if Endpoint.armed and data[16:]==b'alpha'.ljust(4096,b'\0'):
                assert data[:8]==bytes.fromhex('6744669800000000')
                data=data[:4]+bytes.fromhex('00000005')+data[8:16]
                Endpoint.failed+=1
                Endpoint.armed=False
            self.conn.sendall(data)
    def intercept(sock):
        conn,addr=accept(sock)
        return (Endpoint(conn),addr) if sock is cache.listener else (conn,addr)
    def launch(args,**kw):
        if '-machine' in args:
            old='file='+str(m.disk)
            assert sum(old in opt for opt in args)==1
            args=[opt.replace(old,'file='+cache.url) for opt in args]
        return proc(args,**kw)
    with patch.object(socket.socket,'accept',intercept),cache,patch.object(subprocess,'Popen',launch),primary(m,18,29) as x:
        assert mount(x)[5]==3
        Endpoint.armed=True
        assert press(x,'ret',mode=14)[3]==b'alpha'
        data=[x.u(off) for off in (k.FAILURE,k.SWITCHES,k.RETRIES,k.ONLINE,k.MASK,k.LIMIT)]
        print('FAILED_READ',Endpoint.failed,cache.writes,*data,o.nv.hex(),flush=True)
        assert Endpoint.failed==1 and cache.writes==0 and data==[2,1,1,2,2,29]
        assert x.g.memory(x.p+k.ROOT,32)==o.nv
        press(x,'esc','k',mode=12,note=b'Verified mirror')
        assert press(x,'ret',mode=14)[3]==b'alpha'
    o.check()
    with primary(m,18,29) as x:
        assert mount(x)[5]==3
        assert press(x,'ret',mode=14)[3]==b'alpha'
        press(x,'esc','k',mode=12,note=b'Verified / copies')
    o.check()
    print('PASS NVMe EIO, transparent mirror read, degraded scrub and synchronized reboot')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
