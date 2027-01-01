"""Kill one worker in flight after another publishes a wide edit, then test repair."""
from lab43n import *
from power43 import cut
from volatile43 import Observed,v
from repair43i import flip
from oracle43n import overlay

def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    size=(1<<32)+1
    with patch.object(v,'Guest',Observed),live(m) as x:
        mount(x)
        press(x,'g',*str(a.maximum),'ret',mode=12)
        a.cap=a.maximum;a.commit();a.record();a.disks(x)
        for i,key in enumerate('ab'):
            press(x,'n',key,'ret',mode=12)
            a.put(i,key.encode(),0,bytes(4096));a.disks(x)
        press(x,'h',*str(48<<20),'ret',mode=12)
        press(x,'up','s',*str(size),'ret',mode=12)
        a.put(0,b'a',size,bytes(4096),1,area=12290)
        a.disks(x)
        assert press(x,'ret','f7')[3]==b'00'
        press(x,'backspace','backspace','a','b','ret',mode=12)
        base=4096+(size-1-4096)//4032*4032
        index=size-1-base
        data=bytearray(4032);data[index]=171
        a.put(0,b'a',size,overlay(bytes(4096),{base:data}),1,area=12291)
        a.disks(x)
        count=x.u(k.PROGRESS+k.STRAND)
        assert x.u(k.STATUS+k.STRAND)==2 and 0<count<12288 and x.u(k.OWNER)==0
        cut(x.g)
        print('CUT64',count,12288,a.gen,a.nv.hex(),flush=True)
    o.check()
    with live(m) as x:
        mount(x);a.disks(x)
        assert press(x,'ret','f7')[3]==b'AB' and sizes(x)==(size,size-1)
        assert press(x,'esc','down','ret')[3]==b'' and sizes(x)==(0,0)
        print('SURVIVED',size-1,'AB',0)
    o.check()
    # Flip just the suffix byte in the primary. Even a read of the first
    # window must authenticate the whole extent and fall back to the mirror.
    byte=(FIRST+DATA)*512+12292*4096+64+index
    flip(m.disk,byte)
    with live(m) as x:
        mount(x)
        press(x,'ret',note=b'Replica read')
        assert press(x,'f7',note=b'Replica read')[3]==b'AB'
        press(x,'esc','k',mode=12,note=b'Verified')
        writes=[lab.counters(x.g,dev)[0] for dev in ('release','replica')]
        assert writes==[8192,0]
        a.disks(x)
        print('REPAIRED64',byte,*writes,a.nv.hex())
    o.check()
    print('PASS power cut during concurrent resize, committed high byte and mirror repair')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),262144) as m:test(m)
