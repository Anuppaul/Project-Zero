"""Cut QEMU at both sides of TPM publication during a real desktop install."""
from check40 import *

class Cut(Exception):pass
class Observed(v.Guest):
    def __init__(self,ram,debug,**kw):
        super().__init__(ram,True,**kw)
        self.qmp('cont')
    def close(self):
        if self.proc.poll()==-9:self.release()
        else:super().close()

def test(path,mod,ps,state,raw):
    (path/'nv.img').write_bytes(dist.media([ps[T1]]))
    expected=Oracle(raw);expected.commit(ps[T1])
    for label in ('before_extend','after_extend'):
        try:
            with Service() as srv,patch.object(v,'Guest',Observed),session40(path,1,mod,raw,state,srv) as args:
                x=Trial(*args,ps,srv);x.setup(raw)
                x.select(0);x.preview(T1);x.stop()
                g,p,_=args
                img,labels=net39.build(mod,srv.config,srv.key)
                assert img==v.c.EFI
                pc=p-labels['report']+labels[label]
                assert 'qXfer:features:read+' in g.remote('qSupported')
                assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
                assert g.remote('?').startswith('T05')
                assert g.remote(f'Z1,{pc:x},1')=='OK'
                x.start()
                g.qmp('input-send-event',events=[{'type':'key','data':{'down':True,'key':{'type':'qcode','data':'ret'}}}])
                end=time.monotonic()+12
                while g.qmp('query-status')['running']:
                    assert time.monotonic()<end
                    time.sleep(.02)
                regs=g.regs()
                assert regs['RIP']==pc and regs['CPL']==0 and regs['CR3']==p+0x123000
                assert x.u(CAT+8)==5 and m.stats(g)==(157*512,157,4,0)
                g.proc.kill();assert g.proc.wait(timeout=6)==-9
                cut=g.disk.read_bytes()
                assert cut==expected.raw
                raise Cut
        except Cut:pass
        else:raise AssertionError('missing interruption')
        active=Oracle(raw if label=='before_extend' else cut)
        active.raw=bytearray(cut)
        assert m.nv(state)==active.digest()
        with Service() as srv,session40(path,1,mod,cut,state,srv,False) as args:
            x=Trial(*args,ps,srv);x.oracle=active;x.check()
            if active.gen==5:
                assert x.u(M+140)==2
                x.select(3,True,-2)
            else:
                assert active.gen==6
                x.launch_app(2,2,T1,0)
            x.check();x.stop()
        assert m.nv(state)==active.digest()
        print('PASS SIGKILL',label,'selected generation',active.gen,'disk',t.sha(cut),'TPM',active.digest().hex())
if __name__=='__main__':
    mod,ps=packages()
    with tempfile.TemporaryDirectory() as tmp,profile():
        path=Path(tmp)
        state,raw=install(path,1,mod,ps)
        test(path,mod,ps,state,raw)
