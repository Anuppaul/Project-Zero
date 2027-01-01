"""Two real, overlapping COW replacements, using different NVMe queue pairs."""
from lab43n import *
BG=k.STRAND
def sample(x):
    return [x.u(off+delta) for delta in (0,BG) for off in (k.STATUS,k.SERIAL,k.PROGRESS,k.SLICES,k.START,k.NEED)]+[x.u(off) for off in (k.DUAL,k.OVERLAP,U+64,lab.STATE+8)]
def resize(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    with live(m) as x:
        mount(x)
        press(x,'g',*str(a.maximum),'ret',mode=12)
        a.cap=a.maximum;a.commit();a.record();a.disks(x)
        for row,key in enumerate('ab'):
            press(x,'n',key,'ret',mode=12)
            a.put(row,key.encode(),0,bytes(4096));a.disks(x)
        first=80<<20
        other=24<<20
        t=time.monotonic()
        press(x,'h',*str(first),'ret',mode=12)
        assert x.u(U+0xbf0)==1 and x.u(k.STATUS+BG)==2
        press(x,'ret',mode=12,note=b'File or lane busy')
        assert x.u(k.CONFLICT)==1
        press(x,'u',mode=12,note=b'File or lane busy')
        assert x.u(k.MOUNT)==1
        press(x,'up','s',*str(other),mode=15)
        x.direct('ret')
        x.wait(lambda:x.u(k.STATUS)==2 and x.u(k.OVERLAP)>0,'both I/O queues')
        x.wait(lambda:x.u(k.PROGRESS)>=1800 and x.u(U+0xe1c)>=6,'foreground progress')
        previous_beat=x.u(U+64)
        x.wait(lambda:x.u(U+64)>previous_beat,'panel refreshed')
        screen(x,'parallel')
        x.start()
        previous=sample(x)
        print('PAIR',*previous,flush=True)
        for key,expected in [('f10',3),('g',3),('f9',21)]:
            x.direct(key)
            now=sample(x)
            print('PAIR',*now,flush=True)
            assert now[0]==now[6]==2 and now[4:6]==[20482,6144] and now[10:12]==[2,20480]
            assert all(now[index]>previous[index] for index in (2,3,8,9,12,13,14,15))
            assert x.u(U+128)==expected
            previous=now
        settle(x)
        assert x.u(k.STATUS+BG)==2 and x.u(k.RESULT)==0
        a.put(0,b'a',other,bytes(other),area=20482)
        assert x.g.memory(x.p+j.M,SLOT)==a.meta and x.g.memory(x.p+j.ROOT,32)==a.nv
        a.disks(x)
        print('INTERMEDIATE',a.gen,a.nv.hex(),x.u(k.PROGRESS+BG),round(time.monotonic()-t,4),flush=True)
        x.wait(lambda:not x.u(U+0xbf0) and ui(x)[1][0]==6,'second publication',180)
        settle(x)
        assert ui(x)[0]==12 and x.u(k.ACTIVE)==x.u(k.OWNER)==0
        a.put(1,b'b',first,bytes(first),area=2)
        a.disks(x)
        print('DRAINED',x.u(k.OVERLAP),x.u(k.DUAL),x.u(k.CONFLICT),round(time.monotonic()-t,4),flush=True)
        assert all(x.u(k.SERIAL+base)==x.u(k.FINISHED+base) for base in (0,BG))
        screen(x,'pairdone')
    o.check()
    with live(m) as x:
        mount(x);a.disks(x)
        for keys,size in [(('ret','f7'),other),(('esc','down','ret','f7'),first)]:
            assert press(x,*keys,mode=14)[3]==b'00'*64
            assert sizes(x)==(size,size-64)
            print('REOPEN',*sizes(x))
    o.check()
    print('PASS dual live writes, distinct extents, conflict rejection, input, serialized TPM roots and restart')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),393221) as m:resize(m)
