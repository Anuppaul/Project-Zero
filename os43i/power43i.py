"""Cut real VM writes while data is volatile. Only NBD flush makes bytes durable."""
from audit43i import *
from volatile43 import Cache,Observed,cut,v

def trial(m,op,gen,tag,device,stop,expected=None,fail=False):
    mailbox(m,op,gen,b'note',b'N'*5100)
    before=user_nv(m)
    with Cache(m.disk) as p,Cache(m.path/'replica.img') as r:
        gate=(p,r)[device]
        gate.stop_at=stop
        gate.fail_flush=fail
        proc=subprocess.Popen
        def connect(args,**kw):
            if '-machine' in args:
                for cache in (p,r):
                    orig='file='+str(cache.file)
                    assert sum(orig in arg for arg in args)==1
                    args=[s.replace(orig,'file='+cache.url) for s in args]
            return proc(args,**kw)
        with patch.object(v,'Guest',Observed),patch.object(subprocess,'Popen',connect),vm(m) as machine:
            deadline=time.monotonic()+100
            while not gate.hit.wait(.01):
                serial=lab.serial(m.path)
                if fail and b'PZREL:FAIL' in serial:break
                if not stop and not fail and b'PZ43I:COMMITTED' in serial:break
                assert time.monotonic()<deadline and b'PZREL:FAIL' not in serial,(serial[-250:],p.stats(),r.stats())
            cut(machine)
            states=(p.stats(),r.stats())
            print('CUT',tag,*states,events(m),flush=True)
            if expected is not None:assert states==expected
            if stop:assert gate.hit.is_set() and gate.dirty
            if fail:assert gate.failed and gate.dirty
    after=user_nv(m)
    assert (after!=before)==(not fail and not stop)
    print('NVROOT',before.hex(),after.hex(),flush=True)
    assert ticket(m.state)==m.info['spent'] and lab.enroll(m.state)==m.anchor
    return states

def test(m):
    model=Model(m)
    trial(m,'format',0,'front',0,16897,((33792,1,16896),(0,0,0)))
    model.execute('format')
    model.execute('put',b'note',b'old version')
    dirty=(8192,0,8192)
    clean=(8192,1,0)
    final=(8192+SLOT,2,0)
    pending=(8192+SLOT,1,SLOT)
    for tag,dev,stop,expected,fail in [
            ('copy',1,1,((0,0,0),dirty),False),('payload',0,1,(dirty,clean),False),
            ('copy-root',1,8193,(clean,pending),False),('root',0,8193,(pending,final),False),
            ('flush',0,0,(dirty,clean),True)]:
        trial(m,'put',2,tag,dev,stop,expected,fail)
        assert run(m,'get',2,b'note')==[0,0,4608,0]
        assert (m.path/'mail.img').read_bytes()[4096*512:]==b'old version'.ljust(LIMIT,b'\0')
        assert user_nv(m)==model.nv
    trial(m,'put',2,'published',0,0,(final,final))
    model.change('put',b'note',b'N'*5100)
    model.check()
    model.execute('get',b'note')
    run(m,'put',2,b'note',b'N'*5100,deny=True)
    model.check()
    print('PASS interrupted format and replacement, flush refusal, committed reboot and stale retry')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),147457) as m:test(m)
