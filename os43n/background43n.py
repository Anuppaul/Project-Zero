"""Observe guest input, task execution and scanout during a large background save."""
import sys
from lab43n import *
from flow43n import screen
LENGTH=(96<<20)+123

def progress(x):
    return (x.u(k.STATUS),x.u(k.SERIAL),x.u(k.SLICES),x.u(k.PROGRESS),x.u(k.BOUND),
            x.u(U+64),x.u(lab.STATE+8),x.u(U+128))

def responsive(x,key,mode,app=False):
    before=progress(x)
    start=time.monotonic()
    x.direct(key,app)
    x.wait(lambda:x.u(U+128)==mode and x.u(lab.STATE+8)>before[6],'foreground '+key)
    elapsed=time.monotonic()-start
    after=progress(x)
    print('OVERLAP',key,*before,*after,round(elapsed,4),flush=True)
    assert before[:2]==after[:2]==(2,before[1])
    assert all(after[i]>before[i] for i in [2,3,5,6]) and elapsed<3
    return elapsed

def compare(x,o,value):
    o.change('put',b'log',value)
    visible(x,o)
    assert o.a==o.m.disk.read_bytes() and o.b==(o.m.path/'replica.img').read_bytes()
    print('DISKS',o.gen,sha(o.a),sha(o.b),o.nv.hex(),flush=True)

def test(m):
    o=Model(m);o.execute('format')
    data=b'begin'.ljust(LENGTH,b'\0')
    with live(m) as x:
        mount(x)
        press(x,'g',*str(o.max));commit(x,o,'grow',size=o.max)
        press(x,'n',*'log');commit(x,o,'put',b'log')
        press(x,'ret',*'begin');commit(x,o,'put',b'log',b'begin')
        press(x,'s',*str(LENGTH),mode=15)
        t=time.monotonic()
        x.direct('ret')
        def projected():
            side=x.g.memory(x.p+k.abi.w.SIDE,2048)
            def number(row):
                raw=side[row*64+34:row*64+44].split(b'\0')[0]
                return int(raw) if raw.isdigit() else 0
            done,total=number(22),number(23)
            width=struct.unpack_from('<H',side,24*64+4)[0]
            if done<5600 or total!=24577 or width!=382*done//total:return False
            print('PROJECTED',done,total,width,flush=True)
            return True
        x.wait(projected,'page count and proportional bar')
        # SIDE is visible before the compositor finishes scanning it out.
        # Synchronize with a return to the shell before sampling the GPU.
        beat=x.u(U+64)
        x.wait(lambda:x.u(U+64)>=beat+2 and not x.u(lab.STATE) and
               not x.u(lab.LIVE+24),'published progress')
        assert x.u(k.STATUS)==2
        print('RUNNING',*progress(x),flush=True)
        screen(x,'background')
        samples=[]
        for key,mode in [('f10',3),('g',3),('o',3),('f11',4),('tab',5),('f9',21),('f1',1),('ret',0)]:
            samples.append(responsive(x,key,mode))
            if key=='o':
                assert ui(x)[3]==b'go'
                screen(x,'search')
        assert x.u(lab.LIVE)==2
        samples.append(responsive(x,'a',0,True))
        samples.append(responsive(x,'f7',0,True))
        x.wait(lambda:ui(x)[2].startswith(b'Notes / captured'),'client action')
        screen(x,'application')
        x.wait(lambda:x.u(k.STATUS)==3 and x.u(U+252)==1,'detached completion',180)
        assert x.u(U+128)==0 and x.u(lab.LIVE)==2 and ui(x)[2].startswith(b'Files finished')
        elapsed=time.monotonic()-t
        print('DETACHED',*progress(x),round(elapsed,4),'slowest_s',round(max(samples),4),flush=True)
        x.key('f9')
        assert ui(x)[2].startswith(b'File resized') and x.u(k.SERIAL)==x.u(k.FINISHED)
        compare(x,o,data)
        press(x,'ret','f7',mode=14)
        assert sizes(x)[1]==LENGTH-59
        press(x,'backspace','backspace','a','5')
        data=data[:-1]+b'\xa5'
        commit(x,o,'put',b'log',data)
        print('LARGE',len(data),sha(data),flush=True)
    o.check()
    with live(m) as x:
        mount(x);visible(x,o)
        assert press(x,'ret','f7',mode=14)[3]==b'00'*58+b'A5'
        print('TAIL',sizes(x)[1],ui(x)[3][-2:].decode(),flush=True)
    o.check()
    print('PASS large asynchronous save, focus, search, client input, completion and cold tail')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),524293) as m:test(m)
