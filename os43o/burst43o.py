"""Exercise every slot of the default arena with pending physical commands."""
from scale43o import *
def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    with live(m,depth=16) as x:
        mount(x)
        press(x,'g','3','2','ret',mode=12)
        a.cap=32;a.commit();a.record();a.disks(x)
        for i,key in enumerate('abcdefghijklmnop'):
            press(x,'n',key,'ret',mode=12)
            a.put(i,key.encode(),0,bytes(4096));a.disks(x)
    o.check()
    with gated(m) as (gate,watch),live(m,depth=16) as x:
        mount(x);a.disks(x)
        assert x.u(k.LIMIT)==16 and x.u(k.SECOND)==1
        # Drive individual USB edges on guest acknowledgement. Waiting for
        # multiple extra repaints on every key would consume the held I/O's
        # finite timeout before the sixteenth submission.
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
            for i in range(15):
                if i:fast('down')
                fast('h',*str(i+1),'ret')
                if i==0:assert gate.held.wait(3)
                count=i+1
                until(lambda:x.u(k.OTHER)==(2<<count)-2)
                print('LEASE',count,x.u(k.BG),x.u(k.LIVECOUNT),x.u(k.READY),x.u(k.OTHER),x.u(k.WAITS+k.STRAND),flush=True)
                assert x.u(k.BG)==x.u(k.LIVECOUNT)==count
            fast('down','h','1','6','ret')
            until(lambda:ui(x)[2].startswith(b'File or lane busy'))
            assert x.u(k.FULLPOOL)==1
            fast('esc','s','1','6','ret')
            until(lambda:x.u(k.OTHER)==65535)
            assert x.u(k.PEAK)==x.u(k.LIVECOUNT)==16
            for slot in range(16):
                ns=1
                block=16+(slot-1)%16
                queue(x,slot+1,1,ns,8+DATA+8*block)
            before=x.u(lab.STATE+8)
            fast('f10','g')
            until(lambda:ui(x)[3]==b'g')
            assert ui(x)[0]==3 and ui(x)[3]==b'g'
            fast('f9')
            until(lambda:ui(x)[0]==21)
            print('SATURATED',x.u(k.READY),x.u(k.ACTIVE),x.u(k.OTHER),x.u(k.PEAK),x.u(k.FULLPOOL),before,x.u(lab.STATE+8),flush=True)
            assert x.u(k.OTHER)==65535 and x.u(lab.STATE+8)>before and not gate.release.is_set()
        finally:gate.release.set()
        x.wait(lambda:x.u(k.LIVECOUNT)==0 and x.u(k.BG)==0 and not x.u(U+0xe10),'drained',180)
        settle(x)
        assert all(x.u(k.RESULT+k.delta(i))==0 for i in range(16))
        assert all(x.u(off)==0 for off in (k.OWNER,k.PLAN,k.ACTIVE,k.READY,k.OTHER,k.INFLIGHT))
        assert x.u(k.LEASES)==x.u(k.RETURNS)
        print('DRAIN',x.u(k.PEAK),x.u(k.LIVECOUNT),x.u(k.LEASES),x.u(k.RETURNS))
        assert sorted(g for g in watch.seen if g>18)==list(range(19,35)),sorted(watch.seen)
        done=set()
        for gen,receipt in sorted(watch.seen.items()):
            if gen<=18:continue
            changed={i for i in range(16) if struct.unpack_from('<I',receipt,520+i*128)[0]}-done
            assert len(changed)==1
            row=changed.pop();done.add(row)
            area=16+row
            Directory.put(a,row,bytes([97+row]),row+1,bytes(4096),area=area)
            assert a.meta==receipt
            o.store(528+8*area,bytes(4096))
            o.store(264*((gen-1)%2),receipt)
            o.nv=a.nv;o.gen=gen
            print('PUBLISH',gen,row,area,sha(receipt),a.nv.hex())
        assert x.g.memory(x.p+j.M,SLOT)==a.meta and x.g.memory(x.p+j.ROOT,32)==o.nv
        assert o.a==m.disk.read_bytes() and o.b==(m.path/'replica.img').read_bytes()
        assert user_disk_root(x)==a.nv
    o.check()
    with live(m,depth=16) as x:
        mount(x);a.disks(x)
        for i in range(16):
            if i:press(x,'down')
            assert sizes(x)[0]==i+1
            assert press(x,'ret')[3]==b'00'*(i+1)
            press(x,'esc')
    o.check()
    print('PASS sixteen simultaneous file operations, distinct queues and cold reads')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
