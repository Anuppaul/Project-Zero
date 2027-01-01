"""Copy two different maximum-length files concurrently. Check every resulting byte."""
from lab43l import *
from oracle43l import overlay

MAX=(1<<64)-1
def test(m):
    o=Model(m)
    o.execute('format')
    a=Audit(o)
    files=[]
    with live(m) as x:
        mount(x)
        press(x,'g',*str(a.maximum),'ret',mode=12)
        a.cap=a.maximum
        a.commit();a.record();a.disks(x)
        for index,(name,pages,value) in enumerate([('a',1024,'aa'),('b',8192,'bb')]):
            press(x,'n',name,'ret',mode=12)
            a.put(index,name.encode(),0,bytes(4096));a.disks(x)
            prefix=bytes(pages*4096)
            press(x,'s',*str(len(prefix)),'ret',mode=12)
            a.put(index,name.encode(),len(prefix),prefix);a.disks(x)
            press(x,'s',*str(MAX),'ret',mode=12)
            a.put(index,name.encode(),MAX,prefix,pages);a.disks(x)
            assert press(x,'ret','f7')[3]==b'00'*63
            press(x,'backspace','backspace',*value,'ret',mode=12)
            off=(MAX-1-len(prefix))%4032
            record=bytearray(4032)
            record[off]=int(value,16)
            data=overlay(prefix,{MAX-1-off:record})
            a.put(index,name.encode(),MAX,data,pages);a.disks(x)
            files.append(data)
        press(x,'b','z','ret',mode=12)
        assert x.u(k.STATUS+k.STRAND)==2
        press(x,'up','c','y',mode=17)
        x.direct('ret')
        x.wait(lambda:x.u(k.STATUS)==2 and x.u(k.OVERLAP)>0,'dual copies')
        active=[x.u(q+lane) for lane in (0,k.STRAND) for q in (k.OP,k.START,k.NEED,k.PROGRESS)]
        print('COPIES',*active,x.u(k.OVERLAP),flush=True)
        assert active[:3]==[41,17411,1025] and active[4:7]==[41,9218,8193]
        settle(x)
        assert x.u(k.STATUS+k.STRAND)==2 and not x.u(k.RESULT)
        a.put(3,b'y',MAX,files[0],1024,17411)
        # The slow copy has only written zero-prefix pages over its own
        # previously zeroed extent. Check both full disks before it publishes.
        x.stop()
        assert x.u(k.PROGRESS+k.STRAND)<8191 and x.u(k.STATUS+k.STRAND)==2
        a.disks(x)
        x.start()
        x.wait(lambda:not x.u(U+0xbf0) and ui(x)[1][0]==12,'second copy',180)
        settle(x)
        a.put(2,b'z',MAX,files[1],8192,9218);a.disks(x)
        assert not x.u(k.RESULT+k.STRAND) and not x.u(k.ACTIVE)
    o.check()
    with live(m) as x:
        mount(x);a.disks(x)
        for i,value in enumerate([b'AA',b'BB',b'BB',b'AA']):
            moves=['esc','down'] if i else []
            assert press(x,*moves,'ret','f7')[3]==b'00'*62+value
            assert sizes(x)==(MAX,MAX-63)
            print('COPYTAIL',i,*sizes(x),value.decode())
    o.check()
    print('PASS simultaneous sparse copies, both publishing, cold source and destination tails')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),327681) as m:test(m)
