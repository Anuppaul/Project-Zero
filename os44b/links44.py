"""Demonstrate that a link to a real sibling on PZFS cannot mint a grant."""
from verify44b import mount, opened, state
from lab44b import rig, machine, install, launch, catalog, close, frame, lab, keypress
from access44 import HERE, TICKET, SLOT, CHOICE, READS, DELIVERED


def run():
    pages = HERE.parent/'os44a'/'pages'
    src, dst = [(pages/name).read_bytes() for name in ('bangla.html','guide.html')]
    assert b'href="guide.html"' in src
    with machine({'bangla.html':src, 'guide.html':dst}) as (m,pkg,medium,o):
        oracle = lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            pa = launch(x,pkg)
            mount(x)
            opened(x,pa)
            def ticket():
                return tuple(x.u(field) for field in (SLOT, TICKET, CHOICE, READS, DELIVERED))
            assert ticket()==(2,1,0,1,len(src))
            assert x.g.memory(pa[4]+2048,len(src))==src
            frame(x,'link_source')
            for key in ('n','ret'):
                keypress(x,pa,key)
                assert ticket()==(2,1,0,1,len(src))
                assert state(x,pa)[6:]==(1,1,1)
                assert x.g.memory(pa[4]+2048,len(src))==src
            frame(x,'one_file_only')
            print('PASS N and Enter on a real sibling link did not change the ticket, ordinal or bytes read')
            mount(x)
            # Remounting may revoke the old grant while MOUNT is zero.
            # A new file then starts a fresh redraw and packet count.
            previous = state(x,pa)
            print('REMOUNT', ticket(), previous)
            x.key('down')
            x.key('o')
            print('SELECT', ticket(), state(x,pa), rig.ui(x)[:3])
            x.wait(lambda:ticket()[4]==len(src)+len(dst) and state(x,pa)[5]>previous[5]
                   and not rig.ui(x)[0], 'second file paint', 20)
            assert ticket()==(2,2,1,2,len(src)+len(dst)),ticket()
            assert x.g.memory(pa[4]+2048,len(dst))==dst
            assert state(x,pa)[6:] == (1,previous[7]+1,0)
            assert state(x,pa)[3]==12
            frame(x,'granted_sibling')
            close(x)
            catalog(x,oracle)
            assert not x.u(SLOT)
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS second explicit selection issued a new grant and delivered guide.html')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    run()
