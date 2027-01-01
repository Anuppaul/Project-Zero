"""Additional guest regressions for history eviction and tab-scoped file release."""
from session44c import Session, rig, machine, install, launch, catalog, lab, close, files
from core44c import HERE


def run():
    with machine({'river.html': (HERE/'pages'/'river.html').read_bytes()}) as (m,pkg,medium,o):
        expected = lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,expected,pkg)
            b = Session(x,launch(x,pkg))
            for i in range(20):
                view = b.key('g' if i%2==0 else 'h')
                assert view[2] == (3 if i%2==0 else 1)
                assert view[10:12] == (min(16,i+1),0)
            for i in range(16):
                view = b.key('left')
                assert view[2] == (3 if i%2==0 else 1)
                assert view[10:12] == (15-i,i+1)
            assert b.key('right')[10:12] == (1,15)
            assert b.key('h')[10:12] == (2,0)
            assert b.key('end')[6] == 6
            assert b.key('t')[:3] == (1,2,3)
            assert b.key('t')[:3] == (2,3,3)
            print('PASS 20 visits, 16 retained Back steps, Forward and branch truncation')

            def grant():
                b.key('o')
                x.wait(lambda:rig.ui(x)[0]==2,'Files')
                x.key('v')
                x.key('o')
                x.wait(lambda:b.disk()[5] and not rig.ui(x)[0],'open')
                assert b.web()[8] and b.disk()[6] and x.u(files.SLOT)==2

            def released():
                assert not b.web()[8] and not b.disk()[6] and not x.u(files.SLOT)
                assert b.fields(0x700,'2304s')[0] == bytes(2304)

            grant()
            view = b.click(290,16)
            assert view[:3] == (1,2,0) and view[8] and x.u(files.SLOT)==2
            view = b.key('1')
            assert view[:3] == (0,2,1) and view[6]==6 and view[10:12]==(2,0)
            released()
            assert b.key('2')[:3] == (1,2,3)
            released()
            grant()
            assert b.key('w')[:3] == (0,1,1)
            released()
            grant()
            assert b.key('g')[2]==3
            released()
            print('PASS inactive close kept file, switch, active close and navigation dropped grant and cleared input')
            close(x)
            catalog(x,expected)
        o.check()
        assert lab.m.nv(m.state)==expected.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS history and grant session, disk and TPM checks')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    run()
