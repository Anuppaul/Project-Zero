"""Remove power after one of two live files has been rebuilt on a fresh disk."""
from replacement43u import *
from power43 import arm,reached,cut
from volatile43 import Observed,v
from components43u import build

def test(m):
    o=Model(m)
    o.execute('format')
    o.execute('put',b'one',b'alpha')
    o.execute('put',b'two',b'bravo')
    _,labels,_=build(m.sectors,m.eui,m.pair)
    where=labels['j_rebuild_next']
    with patch.object(v,'Guest',Observed),bay(m) as x:
        manual(x)
        eject(x,'copyctl')
        new=insert(m,x,'newctl')
        x.stop()
        pc=x.p-labels['report']+where
        arm(x.g,pc)
        x.start()
        x.g.qmp('input-send-event',events=[{'type':'key','data':{'down':True,'key':{'type':'qcode','data':'j'}}}])
        regs=reached(x.g,pc)
        assert regs['CR3']==x.p+0x123000
        assert x.u(k.STEPS)==x.u(k.REBUILT)==1 and x.u(k.ONLINE)==1
        cut(x.g)
    expected=bytearray(len(o.b))
    expected[:512]=o.b[:512]
    start=(8+DATA)*512
    expected[start:start+5]=b'alpha'
    assert expected==new.read_bytes() and m.disk.read_bytes()==o.a
    assert user_nv(m)==o.nv
    print('INTERRUPTED_JOIN',where,sha(expected),o.nv.hex(),flush=True)
    with bay(m,new) as x:
        assert manual(x)[5]==1 and trace(x,'partial')=='copyctl'
        assert press(x,'down','ret')[3]==b'bravo'
        press(x,'esc','j',mode=12,note=b'Mirror rebuilt')
        assert x.u(k.STEPS)==x.u(k.REBUILT)==2
        assert trace(x,'resumed')=='copyctl'
        expected[start+4096:start+4101]=b'bravo'
        expected[4096:4096+SLOT]=o.b[4096:4096+SLOT]
        assert expected==new.read_bytes()
        print('REJOINED',sha(expected),o.nv.hex())
    o.check()
    with bay(m,new) as x:
        assert manual(x)[5]==3 and trace(x,'cold')=='copyctl'
        assert press(x,'ret')[3]==b'alpha'
        assert press(x,'esc','down','ret')[3]==b'bravo'
        press(x,'esc','k',mode=12,note=b'Verified')
        assert expected==new.read_bytes()
    o.check()
    print('PASS interrupted mirror rebuild, primary-only remount, retry, cold paired reads and scrub')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
