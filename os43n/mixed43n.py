"""Unequal queue limits. Five concurrent COW writers can only use split extents."""
from scale43n import *
from fragment43n import Scatter
import runs43n as runs

def mixed(m):
    o=Model(m);o.execute('format')
    a=Scatter(o)
    with live(m) as x:
        mount(x)
        press(x,'g','2','0','ret',mode=12)
        a.cap=20;a.commit();a.record();a.disks(x)
        for row,name in enumerate('abcdefghijklmnopqrs'):
            press(x,'n',name,'ret',mode=12)
            a.publish(row,name.encode(),b'',[(row,1)]);a.disks(x)
        press(x,*(['up']*18))
        for row in range(1,19,2):
            press(x,*(['down']*((row+1)//2)),'delete','ret',mode=12)
            a.publish(row);a.disks(x)
    o.check()
    with gated(m) as (gate,watch),live(m,depth=8,mirror_depth=5) as x:
        mount(x);a.disks(x)
        assert a.gen==30 and x.u(k.LIMIT)==5 and x.u(k.SECOND)
        def until(ok):
            end=time.monotonic()+6
            while not ok():
                assert time.monotonic()<end,(ui(x),x.u(k.OTHER))
                time.sleep(.001)
        def send(*keys):
            for key in keys:
                before=x.u(U+192)
                x.send(key,True)
                try:until(lambda:x.u(U+192)>before)
                finally:x.send(key,False)
                if key in ('esc','down'):until(lambda:not x.u(U+0xe10) and x.u(U+128)==12)
        gate.armed=True
        try:
            for job in range(5):
                if job:send('down')
                if job==4:
                    send('h','1','ret')
                    until(lambda:x.u(k.FULLPOOL)==1)
                    send('esc')
                send('s' if job==4 else 'h',*str(4097+job),'ret')
                if not job:assert gate.held.wait(3)
                mask=31 if job==4 else (4<<job)-2
                until(lambda:x.u(k.OTHER)==mask)
                slot=(job+1)%5
                plan=x.g.memory(x.p+runs.VEC+k.delta(slot),16)
                assert x.u(runs.COUNT+k.delta(slot))==2
                assert struct.unpack('<4I',plan)==(4*job+1,1,4*job+3,1)
                print('PLANNED',job,slot,mask,*struct.unpack('<4I',plan),flush=True)
            for job in range(5):queue(x,(job+1)%5+1,1,1,8+DATA+8*(job*4+1))
            assert x.u(k.LIVECOUNT)==5 and x.u(k.ACTIVE)==31 and x.u(k.FULLPOOL)==1
            print('ASYMMETRIC',x.u(k.LIMIT),x.u(k.PEAK),x.u(k.OTHER),x.u(k.FULLPOOL))
        finally:gate.release.set()
        x.wait(lambda:not x.u(k.LIVECOUNT) and not x.u(k.BG) and not x.u(U+0xe10),'retired',120)
        settle(x)
        assert x.u(k.LEASES)==x.u(k.RETURNS) and not x.u(k.ACTIVE)
        done=set()
        for gen in range(31,36):
            raw=watch.seen[gen]
            changed={i for i in range(5) if struct.unpack_from('<I',raw,520+i*256)[0]}-done
            assert len(changed)==1
            job=changed.pop();done.add(job)
            a.publish(job*2,bytes([97+job*2]),bytes(4097+job),[(job*4+1,1),(job*4+3,1)])
            assert raw==a.meta
            print('MIXED',gen,job,sha(raw),a.nv.hex())
        a.disks(x)
    o.check()
    with live(m) as x:
        mount(x);a.disks(x)
        for i in range(5):
            if i:press(x,'down')
            assert press(x,'ret','f7')[3]==b'00'*(1+i)
            assert sizes(x)==(4097+i,4096)
            print('MIXEDCOLD',i,*sizes(x))
            press(x,'esc')
    o.check()
    print('PASS asymmetric controller admission, five simultaneous split allocations, publication and cold reads')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:mixed(m)
