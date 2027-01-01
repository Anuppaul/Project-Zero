"""Eight ordinary asynchronous resizes on raw QEMU images, without response holds."""
from lab43p import *

def run(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    lengths=[(32-3*i)*(1<<20)+i+1 for i in range(8)]
    starts=[8+sum((size+4095)//4096 for size in lengths[:i]) for i in range(8)]
    with live(m) as x:
        mount(x)
        press(x,'g',*str(a.maximum),'ret',mode=12)
        a.cap=a.maximum;a.commit();a.record();a.disks(x)
        for i,key in enumerate('abcdefgh'):
            press(x,'n',key,'ret',mode=12)
            a.put(i,key.encode(),0,bytes(4096));a.disks(x)
        def until(ok,timeout=8):
            deadline=time.monotonic()+timeout
            while not ok():
                assert time.monotonic()<deadline,(ui(x),x.u(k.LIVECOUNT),x.u(k.READY))
                time.sleep(.001)
        def fast(*keys):
            for key in keys:
                old=x.u(U+192)
                x.send(key,True)
                try:until(lambda:x.u(U+192)>old)
                finally:x.send(key,False)
                if key=='up':until(lambda:not x.u(U+0xe10) and x.u(U+128)==12)
        t=time.monotonic()
        for index,length in enumerate(lengths):
            if index:fast('up')
            fast('h' if index!=7 else 's',*str(length),'ret')
            slot=(index+1)%8
            until(lambda:x.u(k.STATUS+k.delta(slot))==2 and x.u(k.PROGRESS+k.delta(slot))>0)
            assert x.u(k.START+k.delta(slot))==starts[index]
            print('GROWING',index+1,x.u(k.LIVECOUNT),x.u(k.READY),x.u(k.START+k.delta(slot)),length,flush=True)
        def sample():
            result=[x.u(k.PROGRESS+k.delta((i+1)%8)) for i in range(8)]
            assert x.u(k.LIVECOUNT)==8 and x.u(k.READY)==255
            print('WAVE',*result,x.u(k.TOGETHER),x.u(lab.STATE+8),round(time.monotonic()-t,4),flush=True)
            return result
        initial=sample()
        x.direct('f10');x.direct('g')
        assert ui(x)[3]==b'g'
        during=sample()
        x.direct('f9')
        assert ui(x)[0]==21
        after=sample()
        assert all(0<p<q<r<(size+4095)//4096 for p,q,r,size in zip(initial,during,after,lengths))
        with presented(x,8):screen(x,'eight')
        # Read the alternate metadata slots as they are written. Keep each
        # generation's final contents and compare to the independent model.
        seen={}
        with (m.path/'replica.img').open('rb',buffering=0) as stream:
            deadline=time.monotonic()+300
            while True:
                drained=not x.u(k.LIVECOUNT)
                for slot in range(2):
                    stream.seek((8+slot*STRIDE)*512)
                    raw=stream.read(SLOT)
                    gen=struct.unpack_from('<Q',raw,40)[0]
                    if gen>10:seen[gen]=raw
                if drained:break
                assert time.monotonic()<deadline
                time.sleep(.005)
        x.wait(lambda:not x.u(k.BG) and not x.u(U+0xe10),'retired')
        settle(x)
        assert x.u(k.LEASES)==x.u(k.RETURNS) and not x.u(k.ACTIVE)
        print('RETIRED',x.u(k.PEAK),x.u(k.LIVECOUNT),x.u(k.LEASES),x.u(k.RETURNS),x.u(k.TOGETHER),round(time.monotonic()-t,4))
        assert sorted(seen)==list(range(11,19)),sorted(seen)
        done=set()
        for gen,raw in sorted(seen.items()):
            changed={i for i in range(8) if struct.unpack_from('<I',raw,520+i*128)[0]}-done
            assert len(changed)==1
            row=changed.pop();done.add(row)
            size=lengths[7-row];area=starts[7-row]
            buf=bytes((size+4095)&~4095)
            Directory.put(a,row,bytes([97+row]),size,buf,area=area)
            assert a.meta==raw
            o.store(528+8*area,buf);o.store(264*((gen-1)%2),raw)
            o.gen=gen;o.nv=a.nv
            print('PUBLISH',gen,row,area,sha(raw),a.nv.hex())
        a.disks(x)
    o.check()
    with live(m) as x:
        mount(x);a.disks(x)
        for row,length in enumerate(reversed(lengths)):
            if row:press(x,'down')
            assert sizes(x)[0]==length
            print('COLDROW',row,length)
    o.check()
    print('PASS eight simultaneous resizes on raw disks, GUI input, publication, remount and allocation audit')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),491525) as m:run(m)
