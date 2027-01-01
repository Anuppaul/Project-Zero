"""Cut the one-pair to two-pair upgrade before TPM extension and retry it."""
from tier43u import *

def test(m):
    o=Model(m);o.execute('format')
    a=Tiers(o)
    _,labels,_=build(m.sectors,m.eui,m.pair)
    where=labels['j_before_publish']
    with patch.object(v,'Guest',Observed),expansion(m) as x:
        mount(x);a.grow(x)
        for idx in (2,3):
            add(m,x,idx,P)
            a.extra.append(bytearray(header(o.b[8:40],idx,P)+bytes(4096*P)))
        oldroot=a.nv
        oldmeta=bytes(a.meta)
        x.stop()
        pc=x.p-labels['report']+where
        arm(x.g,pc);x.start();x.send('e',True)
        regs=reached(x.g,pc)
        assert regs['CR3']==x.p+0x123000 and x.u(k.STAGE)==24
        cut(x.g)
    assert user_nv(m)==oldroot and [p.read_bytes() for p in drives(m)]==a.extra
    a.version=b'PZFSU001'
    a.maximum+=P;a.cap=a.maximum
    a.commit();a.record()
    assert m.disk.read_bytes()==o.a and (m.path/'replica.img').read_bytes()==o.b
    print('UPGRADE_CUT',where,oldroot.hex(),a.nv.hex(),sha(a.meta),flush=True)
    with expansion(m,range(4)) as x:
        assert mount(x)[0]==2 and x.u(k.DISKS)==1 and x.u(k.PAGES)==2249
        assert x.g.memory(x.p+k.ROOT,32)==oldroot and x.g.memory(x.p+j.M,SLOT)==oldmeta
        print('ORIGINAL_PAIR',x.u(k.PAGES),x.u(k.DISKS),oldroot.hex(),sha(oldmeta))
        press(x,'e',mode=12,note=b'Paired disks added')
        a.check(x,'retry')
    o.check()
    with expansion(m,range(4)) as x:
        assert mount(x)[0]==3
        a.check(x,'cold')
        press(x,'e',mode=12)
        assert x.u(k.RESULT)==0xffffffea
        a.check(x,'limit')
    o.check()
    print('PASS interrupted second pair, first range preserved, retry, cold mount and third-pair refusal')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
