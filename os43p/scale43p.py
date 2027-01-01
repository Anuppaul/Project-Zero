"""Hold a real mirror response to observe admission, eight pending queues and drain."""
from queues43p import *
from contextlib import contextmanager

class Watch:
    # The external cache flushes the bytes the guest wrote. Save the whole
    # mirror directory before each new generation can overwrite an older slot.
    def __init__(self,path):
        self.path=path
        self.seen={}
    def __str__(self):return str(self.path)

@contextmanager
def gated(m):
    path=m.path/'replica.img'
    gate=Gate(path,16)
    watch=Watch(path)
    gate.file=watch
    # Record the final flushed contents of each slot up to the first
    # subsequent write to that slot, including all 33 metadata transfers.
    def flush(data):
        path.write_bytes(data)
        for slot in (0,1):
            at=4096+slot*STRIDE*512
            gen=struct.unpack_from('<Q',data,at+40)[0]
            if gen>=10:watch.seen[gen]=bytes(data[at:at+SLOT])
    watch.write_bytes=flush
    original=subprocess.Popen
    accept=socket.socket.accept
    def intercept(sock):
        conn,addr=accept(sock)
        return (gate.relay(conn),addr) if sock is getattr(gate,'listener',None) else (conn,addr)
    def launch(args,**kw):
        if '-machine' in args:
            orig='file='+str(path)
            assert sum(orig in s for s in args)==1
            args=[s.replace(orig,'file='+gate.url) for s in args]
        return original(args,**kw)
    with patch.object(socket.socket,'accept',intercept),gate,patch.object(subprocess,'Popen',launch):
        yield gate,watch

def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    with live(m) as x:
        mount(x)
        for i,key in enumerate('abcdefgh'):
            press(x,'n',key,'ret',mode=12)
            a.put(i,key.encode(),0,bytes(4096));a.disks(x)
    o.check()
    with gated(m) as (gate,watch),live(m) as x:
        mount(x);a.disks(x)
        assert x.u(k.LIMIT)==8 and x.u(k.SECOND)==1
        # Drive individual USB edges on guest acknowledgement. Waiting for
        # multiple extra repaints on every key would consume the held I/O's
        # finite timeout before the eighth submission.
        def until(ok):
            start=time.monotonic()
            while not ok():
                assert time.monotonic()-start<6,(ui(x),x.u(k.OTHER),x.u(k.WAITS+k.STRAND))
                time.sleep(.001)
        def fast(*keys):
            for key in keys:
                old=x.u(U+192)
                x.send(key,True)
                try:until(lambda:x.u(U+192)>old)
                finally:x.send(key,False)
                if key in ('esc','down'):
                    until(lambda:not x.u(U+0xe10) and x.u(U+128)==12)
        gate.armed=True
        try:
            for i in range(7):
                if i:fast('down')
                fast('h',str(i+1),'ret')
                if i==0:assert gate.held.wait(3)
                count=i+1
                until(lambda:x.u(k.OTHER)==(2<<count)-2)
                print('LEASE',count,x.u(k.BG),x.u(k.LIVECOUNT),x.u(k.READY),x.u(k.OTHER),x.u(k.WAITS+k.STRAND),flush=True)
                assert x.u(k.BG)==x.u(k.LIVECOUNT)==count
            fast('down','h','8','ret')
            until(lambda:ui(x)[2].startswith(b'File or lane busy'))
            assert x.u(k.FULLPOOL)==1
            fast('esc','s','8','ret')
            until(lambda:x.u(k.OTHER)==255)
            assert x.u(k.PEAK)==x.u(k.LIVECOUNT)==8
            for slot in range(8):
                ns=1
                block=8+(slot-1)%8
                queue(x,slot+1,1,ns,8+DATA+8*block)
            before=x.u(lab.STATE+8)
            fast('f10','g')
            until(lambda:ui(x)[3]==b'g')
            assert ui(x)[0]==3 and ui(x)[3]==b'g'
            fast('f9')
            until(lambda:ui(x)[0]==21)
            print('SATURATED',x.u(k.READY),x.u(k.ACTIVE),x.u(k.OTHER),x.u(k.PEAK),x.u(k.FULLPOOL),before,x.u(lab.STATE+8),flush=True)
            assert x.u(k.OTHER)==255 and x.u(lab.STATE+8)>before and not gate.release.is_set()
        finally:gate.release.set()
        x.wait(lambda:x.u(k.LIVECOUNT)==0 and x.u(k.BG)==0 and not x.u(U+0xe10),'drained',180)
        settle(x)
        assert all(x.u(k.RESULT+k.delta(i))==0 for i in range(8))
        assert all(x.u(off)==0 for off in (k.OWNER,k.PLAN,k.ACTIVE,k.READY,k.OTHER,k.INFLIGHT))
        assert x.u(k.LEASES)==x.u(k.RETURNS)
        print('DRAIN',x.u(k.PEAK),x.u(k.LIVECOUNT),x.u(k.LEASES),x.u(k.RETURNS))
        assert sorted(watch.seen)==list(range(10,18)),sorted(watch.seen)
        done=set()
        for gen,receipt in sorted(watch.seen.items()):
            changed={i for i in range(8) if struct.unpack_from('<I',receipt,520+i*128)[0]}-done
            assert len(changed)==1
            row=changed.pop();done.add(row)
            area=8+row
            Directory.put(a,row,bytes([97+row]),row+1,bytes(4096),area=area)
            assert a.meta==receipt
            o.store(528+8*area,bytes(4096))
            o.store(264*((gen-1)%2),receipt)
            o.nv=a.nv;o.gen=gen
            print('PUBLISH',gen,row,area,sha(receipt),a.nv.hex())
        assert x.g.memory(x.p+j.M,SLOT)==a.meta and x.g.memory(x.p+j.ROOT,32)==o.nv
        assert o.a==m.disk.read_bytes() and o.b==(m.path/'replica.img').read_bytes()
        assert user_disk_root(x)==a.nv
        # Reuse a retired slot, now without the gate.
        previous=x.u(k.SERIAL+k.STRAND)
        press(x,'h','9','ret',mode=12)
        x.wait(lambda:x.u(k.BG)==0 and x.u(k.SERIAL+k.STRAND)>previous,'slot reuse')
        settle(x)
        row=ui(x)[1][1]
        area=a.plan(1)
        Directory.put(a,row,bytes([97+row]),9,bytes(4096),area=area)
        o.store(528+8*area,bytes(4096))
        o.store(264,a.meta)
        o.nv=a.nv;o.gen=18
        assert a.meta==watch.seen[18] and user_disk_root(x)==a.nv
        print('REUSED',row,area,previous,x.u(k.SERIAL+k.STRAND),sha(a.meta),a.nv.hex())
    o.check()
    with live(m,dual=False,depth=4) as x:
        mount(x)
        assert x.u(k.LIMIT)==4 and x.u(k.SECOND)==0
        print('LEGACY_POOL',x.u(k.LIMIT),x.u(k.SECOND))
        for i in range(8):
            if i:press(x,'down')
            assert sizes(x)[0]==(9 if i==row else i+1)
            assert press(x,'ret')[3]==b'00'*sizes(x)[0]
            press(x,'esc')
        assert user_disk_root(x)==a.nv
    o.check()
    print('PASS elastic lease and reclamation, full pool, independent queues and legacy remount')

def user_disk_root(x):return x.g.memory(x.p+j.ROOT,32)
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
