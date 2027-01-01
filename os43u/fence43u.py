"""Cold admission must not accept two losses, the wrong role or a stale work label."""
from tier43u import *

def test(m):
    o=Model(m);o.execute('format')
    a=Tiers(o)
    with expansion(m) as x:
        mount(x);a.grow(x);a.grow(x)
    o.check()
    original=[bytes(b) for b in a.extra]
    for tag,attached in [('both',(0,1)),('split',(0,2)),('role',range(4)),('stale',range(4))]:
        bad=bytearray(original[2])
        if tag=='role':bad[:]=original[3]
        if tag=='stale':
            bad[:8]=b'PZXWORK1'
            bad[48:80]=a.meta[:32]
            assert bad[48:80]!=a.nv
        drives(m)[2].write_bytes(bad)
        with expansion(m,attached) as x:
            press(x,'f9','v',note=b'Volume unavailable')
            assert x.u(k.MOUNT)==x.u(k.ATTEMPTS)==x.u(k.REPAIRED)==0
            assert [p.read_bytes() for p in drives(m)]==[original[0],original[1],bad,original[3]]
            print('FENCED',tag,x.u(k.RESULT),sha(bad),a.nv.hex(),flush=True)
        o.check()
    drives(m)[2].write_bytes(original[2])
    with expansion(m,range(4)) as x:
        mount(x);a.check(x,'returned')
    o.check()
    print('PASS both copies absent, split losses, mismatched role and stale recovery label refused, then clean mount')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
