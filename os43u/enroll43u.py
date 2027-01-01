"""Lose power after writing both capacity labels and slots, before TPM publication."""
from growth43u import *
from power43 import arm,reached,cut
from volatile43 import Observed,v
from components43u import build

def test(m):
    o=Model(m);o.execute('format')
    a=Expanded(o,37)
    _,labels,_=build(m.sectors,m.eui,m.pair)
    where=labels['j_before_publish']
    with patch.object(v,'Guest',Observed),expansion(m) as x:
        mount(x)
        for idx in (0,1):add(m,x,idx,37)
        x.stop()
        pc=x.p-labels['report']+where
        arm(x.g,pc);x.start();x.send('e',True)
        regs=reached(x.g,pc)
        assert regs['CR3']==x.p+0x123000 and x.u(k.STAGE)==24
        cut(x.g)
    assert user_nv(m)==o.nv and [p.read_bytes() for p in disks(m)]==a.extra
    before=o.nv
    a.commit();a.record()
    assert m.disk.read_bytes()==o.a and (m.path/'replica.img').read_bytes()==o.b
    print('EXPANSION_CUT',where,before.hex(),a.nv.hex(),*map(sha,a.extra))
    with expansion(m,(0,1)) as x:
        assert mount(x)[0]==1 and x.u(k.DISKS)==0 and x.u(k.PAGES)==o.max
        assert x.g.memory(x.p+k.ROOT,32)==before
        print('ORIGINAL',x.u(k.PAGES),x.u(k.DISKS),before.hex())
        press(x,'e',mode=12,note=b'Paired disks added')
        a.check(x,'retry')
    o.check()
    with expansion(m,(0,1)) as x:
        assert mount(x)[0]==2 and x.u(k.PAGES)==2270
        a.check(x,'cold')
        press(x,'e',mode=12)
        assert x.u(k.RESULT)==0xffffffea and x.u(k.PAGES)==2270
        a.check(x,'duplicate')
    o.check()
    print('PASS cut before capacity publication, original mount, retry and duplicate refusal')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
