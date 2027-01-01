"""Time QMP key-down to completed guest frame, idle and under a 128 MiB write."""
import statistics
from lab43o import *
from background43o import progress,compare
LENGTH=134217729
def batch(x,active):
    times=[]
    for name in ['down','up']*5:
        before=progress(x)
        ms=x.timed(name)
        after=progress(x)
        assert before[0]==after[0]==2*int(active)
        assert before[1]==after[1] and after[6]==before[6]+1
        if active:assert before[3]<after[3] and before[2]<after[2]
        times.append(ms)
        print('FRAMEKEY',int(active),name,ms,*before,*after,flush=True)
    x.frame('writing' if active else 'idle')
    print('LATENCY',int(active),len(times),round(statistics.median(times),3),max(times),flush=True)

def test(m):
    o=Model(m)
    o.execute('format')
    with live(m) as x:
        batch(x,False)
        mount(x)
        press(x,'g',*str(o.max));commit(x,o,'grow',size=o.max)
        press(x,'n',*'log');commit(x,o,'put',b'log')
        press(x,'ret',*'test');commit(x,o,'put',b'log',b'test')
        press(x,'s',*str(LENGTH))
        t=time.monotonic()
        x.direct('ret')
        x.wait(lambda:x.u(k.PROGRESS)>0 and x.u(k.STATUS)==2,'resident write')
        x.direct('f1')
        batch(x,True)
        x.direct('f9')
        settle(x)
        elapsed=time.monotonic()-t
        assert ui(x)[2].startswith(b'File resized')
        data=b'test'.ljust(LENGTH,b'\0')
        compare(x,o,data)
        print('LARGE',len(data),sha(data),round(elapsed,4),x.u(k.SLICES),flush=True)
    o.check()
    with live(m) as x:
        mount(x);visible(x,o)
        assert press(x,'ret',mode=14)[3]==data[:64].hex().upper().encode()
        assert press(x,'f7',mode=14)[3]==b'00'
        assert sizes(x)[1]==LENGTH-1
        print('TAIL',sizes(x)[1],ui(x)[3].decode(),flush=True)
    o.check()
    print('PASS idle and loaded key-to-frame comparison, 128 MiB plus one, cold boot and final byte')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),458757) as m:test(m)
