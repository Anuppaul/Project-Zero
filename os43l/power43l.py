"""Cut disposable guests during actual live saves. No guest state injection."""
from lab43l import *
from volatile43 import Cache,Observed,cut,v
from power43 import arm,reached
import io

def enter(x):
    x.start()
    x.g.qmp('input-send-event',events=[{'type':'key','data':{'down':True,'key':{'type':'qcode','data':'ret'}}}])

def edit(x,o):
    mount(x);visible(x,o)
    assert press(x,'ret',mode=14)[3]==b'old'
    assert press(x,'backspace','backspace','backspace',*'new')[3]==b'new'
def volatile(m,o,tag,dev,stop):
    with Cache(m.disk) as p,Cache(m.path/'replica.img') as r:
        gate=(p,r)[dev]
        gate.stop_at=stop
        gate.fail_flush=not stop
        proc=subprocess.Popen
        def connect(args,**kw):
            if '-machine' in args:
                for cache in (p,r):
                    orig='file='+str(cache.file)
                    assert sum(orig in arg for arg in args)==1
                    args=[s.replace(orig,'file='+cache.url) for s in args]
            return proc(args,**kw)
        with patch.object(v,'Guest',Observed),patch.object(subprocess,'Popen',connect),live(m) as x:
            edit(x,o)
            if stop:
                enter(x)
                assert gate.hit.wait(25) and gate.dirty
            else:
                press(x,'ret',mode=2,note=b'Storage error')
                assert gate.failed and gate.dirty and not x.u(j.MOUNT)
            cut(x.g)
            print('CUT',tag,p.stats(),r.stats(),flush=True)
            assert gate.writes==(8192 if stop==4097 else 4096) and gate.dirty==4096
            assert gate.barriers==int(stop==4097)
    assert user_nv(m)==o.nv
    print('PRESERVED',tag,o.nv.hex(),flush=True)

def power(m):
    o=Model(m)
    o.execute('format')
    o.execute('put',b'note',b'old')
    with contextlib.redirect_stdout(io.StringIO()),k.resident(m.sectors,m.eui):
        _,labels=lab.native.image(lab.packages()[0],bytes(24),bytes([3])*16,m.pair,True)
    for tag,dev,at in [('mirror',1,1),('primary',0,1),('mirror-slot',1,4097),('primary-slot',0,4097),('flush',0,0)]:
        volatile(m,o,tag,dev,at)
    for label in ('j_before_publish','j_published'):
        with patch.object(v,'Guest',Observed),live(m) as x:
            edit(x,o)
            x.stop()
            pc=x.p-labels['report']+labels[label]
            arm(x.g,pc)
            enter(x)
            regs=reached(x.g,pc)
            assert regs['CR3']==x.p+0x123000
            counts=[lab.counters(x.g,d)[0] for d in ('release','replica')]
            assert counts==[4096+SLOT]*2
            cut(x.g)
            print('BOUNDARY',label,labels[label],*counts,flush=True)
        if label=='j_published':o.change('put',b'note',b'new')
        assert user_nv(m)==o.nv
        print('TPM',label,o.nv.hex(),flush=True)
    o.check()
    with live(m) as x:
        mount(x);visible(x,o)
        assert press(x,'ret',mode=14)[3]==b'new'
    o.check()
    print('PASS seven live power cuts, dirty-cache loss, flush error and both TPM boundaries')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),147457) as m:power(m)
