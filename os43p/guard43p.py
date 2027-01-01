"""Unpaired or untrusted growth must leave the four media and TPM unchanged."""
from expand43p import *

def test(m):
    o=Model(m);o.execute('format')
    for name in ('wrong','unequal','occupied'):
        with expansion(m) as x:
            mount(x)
            add(m,x,0,17)
            add(m,x,1,18 if name=='unequal' else 17,valid=name!='wrong',occupied=name=='occupied')
            snapshots=[p.read_bytes() for p in disks(m)]
            press(x,'e',mode=12)
            assert x.u(k.RESULT)==0xffffffea and x.u(k.PAGES)==o.max and x.u(k.DISKS)==0
            assert not x.u(k.AUTOJOB) and x.u(k.MOUNT)==1 and x.u(k.ONLINE)==3
            assert [p.read_bytes() for p in disks(m)]==snapshots
            assert x.g.memory(x.p+k.ROOT,32)==o.nv
            print('EXPANSION_DENIED',name,x.u(k.RESULT),x.u(k.PAGES),*map(sha,snapshots),o.nv.hex())
            press(x,'k',mode=12,note=b'Verified / copies')
        o.check()
        for path in disks(m):path.rename(path.with_suffix('.'+name))
    print('PASS wrong expansion identity, unequal geometry and nonzero last sector refused with original pair available')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
