"""Headless QEMU mode deferral, repeated register loss and reset under use."""
from check41 import *

def recover(path):
    mod,ps=packages()
    state,raw=install(path,2,mod,ps)
    (path/'nv.img').write_bytes(dist.media([ps[k] for k in dist.FILES]))
    with Service() as srv,session41(path,2,mod,raw,state,srv) as args:
        x=Screen(*args,ps,srv);x.setup(raw)
        # QEMU 10.0.13 with -display none defers the change of pitch.
        # Withhold screendumps until the guest's retry budget expires.
        for k in ['down','up']*5:x.key(k)
        print('Unobserved start, backend / probes / misses / faults',x.reg(12),x.reg(144),x.reg(148),x.reg(44))
        assert x.reg(148)==8 and x.reg(44)==x.reg(48)==1
        x.frame(mode=0,scale=2)
        print('PASS eight deferred-pitch probes, automatic CPU recovery')
        x.key('r');x.frame(scale=2)
        x.key('down');x.frame(mode=1,scale=2);x.key('up')
        x.select(0);x.apply(T1)
        gen=x.launch_app(2,2,T1,0)
        for cycle in range(1,9):
            x.stop()
            port=x.reg(8);reg=1 if cycle%2 else 20
            x.g.qtest(f'outl {port} {reg}')
            assert x.g.qtest(f'inl {port+1}')==1
            x.g.qtest(f'outl {port+1} 0')
            assert x.g.qtest(f'inl {port+1}')==0
            x.start()
            x.key('up',True)
            assert x.app(2,T1,cycle)==gen and x.reg(44)==x.reg(48)==cycle+1
            k=2 if cycle%2 else 1
            x.frame(mode=0,scale=k)
            x.menu();x.key('s');x.frame(mode=0,scale=3-k)
            x.key('r');x.frame(scale=3-k)
            x.key('esc')
            assert x.app(2,T1,cycle)==gen
            digest=x.frame(mode=1,scale=3-k)
            assert x.reg(40)==cycle+1 and x.reg(28)==3+3*cycle
            print('PASS cycle',cycle,'lost register',reg,'scale',3-k,'epoch',x.reg(28),'pixels',digest)
        x.check();x.stop()
        print('PASS repeated recovery',x.checked,'checkpoints',x.reg(40),'resets',x.reg(48),'automatic fallbacks')
    assert m.nv(state)==x.oracle.digest()
    trace(path)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,profile():recover(Path(tmp))
