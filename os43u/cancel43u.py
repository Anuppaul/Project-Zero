"""UI bound checks and cancellation before committing a replacement extent."""
from lab43u import *
from background43u import progress
def interrupt(x,o,keys,mode,tag):
    start=x.u(k.SERIAL)
    old=bytes(o.nv)
    for key in keys:x.direct(key)
    x.wait(lambda:x.u(k.STATUS)==2 and x.u(k.PROGRESS)>0,'running '+tag)
    before=progress(x)
    x.direct('x');settle(x)
    assert x.u(k.STATUS)==0 and x.u(k.SERIAL)==x.u(k.FINISHED)
    print('INTERRUPTED',tag,ui(x)[:3],before,progress(x),x.u(k.RESULT),x.u(k.CANCEL),x.u(k.STAGE),flush=True)
    assert x.u(U+128)==mode and ui(x)[2].startswith(b'Cancelled')
    assert x.g.memory(x.p+k.ROOT,32)==old and x.g.memory(x.p+k.M,len(o.meta))==o.meta
    for path,expected,base in ((o.m.disk,o.a,FIRST),(o.m.path/'replica.img',o.b,8)):
        with path.open('rb') as f:
            at=base*512
            f.seek(at)
            assert f.read(DATA*512)==expected[at:at+DATA*512]
    print('CANCEL',tag,*before,'jobs',x.u(k.SERIAL)-start,old.hex(),flush=True)
def test(m):
    o=Model(m)
    o.execute('format')
    o.execute('put',b'raw',b'original')
    with live(m) as x:
        mount(x)
        for value,note in [('18446744073709551616',b'Invalid value'),('99999999999999999999',b'Invalid value'),
                           ('4294967295',b'No free'),('67108865',b'No free')]:
            press(x,'s',*value,'ret',mode=15,note=note)
            press(x,'esc')
            assert not any(lab.counters(x.g,d)[0] for d in ('release','replica'))
            print('BOUND',value,note.decode(),flush=True)
        press(x,'g',*str(o.max));commit(x,o,'grow',size=o.max)
        length=(32<<20)+65
        data=b'original'.ljust(length,b'\0')
        press(x,'s',*str(length))
        interrupt(x,o,['ret'],15,'resize')
        assert ui(x)[3]==str(length).encode()
        commit(x,o,'put',b'raw',data)
        interrupt(x,o,['ret'],12,'open')
        press(x,'ret',mode=14)
        interrupt(x,o,['f7'],12,'seek')
        visible(x,o)
        press(x,'ret','f7','backspace','backspace','4','1',mode=14)
        interrupt(x,o,['ret'],14,'save')
        assert ui(x)[3]==b'41'
        data=data[:-1]+b'A'
        commit(x,o,'put',b'raw',data)
        press(x,'c',*'clone')
        interrupt(x,o,['ret'],17,'copy')
        assert ui(x)[3]==b'clone'
        commit(x,o,'put',b'clone',data)
        press(x,'k',mode=12,note=b'Verified')
        assert x.u(k.SERIAL)==x.u(k.FINISHED)
    o.check()
    with live(m) as x:
        mount(x);visible(x,o)
        assert press(x,'down','ret','f7')[3]==b'A'
    o.check()
    print('PASS 64-bit bounds, resize, open, seek, save and copy cancellation, draft recovery and retry')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),262144) as m:test(m)
