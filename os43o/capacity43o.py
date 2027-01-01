"""Exercise the physical ceiling, atomic refusal and sparse high water in Files."""
from lab43o import *

def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    def check(x,label):
        a.disks(x)
        assert ui(x)[1][3]==a.cap
        print('CAPACITY',label,a.gen,a.cap,a.maximum,a.nv.hex(),flush=True)
    with live(m,depth=32) as x:
        mount(x)
        press(x,'n','a','ret',mode=12)
        a.put(0,b'a',0,bytes(4096));check(x,'fixed')
        size=(a.maximum-1)*4096
        press(x,'s',*str(size),'ret',mode=15,note=b'No free')
        press(x,'esc','t',mode=12,note=b'Automatic')
        press(x,'s',*str(size),'ret',mode=12)
        a.cap=a.maximum
        a.put(0,b'a',size,bytes(size),area=1);check(x,'full')
        press(x,'s',*'8192','ret',mode=15,note=b'No free')
        press(x,'esc',mode=12);check(x,'refused')
        press(x,'s','1','ret',mode=12)
        a.cap=16
        a.put(0,b'a',1,bytes(4096),area=0);check(x,'released')
        press(x,'s',*str(1<<32),'ret',mode=12)
        a.put(0,b'a',1<<32,bytes(4096),1,area=1);check(x,'sparse')
    o.check()
    with live(m,depth=32) as x:
        mount(x);check(x,'cold')
        tail=press(x,'ret','f7',mode=14)[3]
        assert tail and not tail.strip(b'0') and sizes(x)[0]==1<<32
        print('CAP_TAIL',*sizes(x),len(tail))
    o.check()
    print('PASS fixed quota refusal, physical ceiling, atomic no-space, release, sparse growth and cold tail')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
