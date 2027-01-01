"""Exercise the full 1 MiB maintenance importer with a dense bilingual document."""
from lab44c import rig, machine, install, launch, catalog, close, frame, lab, sha
from verify44b import mount, opened, state
from access44 import READS, DELIVERED, QUANTUM, WINDOW
from time import monotonic


def run():
    size = 1 << 20
    name = 'book.HTML'
    opening = b'<html><body><h1>Delta journal</h1>'
    cycle = '<p>Morning in Bengal</p><p>ভোরের আলো</p>'.encode()
    last = ['One last ferry', 'নদীর ধারে', 'A quiet shore', 'Boats at rest', 'End of book']
    tail = (''.join('<p>'+s+'</p>' for s in last)+'</body></html>').encode()
    reps = (size-len(opening)-len(tail))//len(cycle)
    raw = (opening + cycle*reps).ljust(size-len(tail), b' ')+tail
    count = 1+2*reps+len(last)
    assert len(raw) == size
    print('SOURCE', name, len(raw), count, sha(raw))
    with machine({name:raw}) as (m,pkg,medium,o):
        oracle = lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            pa = launch(x,pkg)
            mount(x)
            opened(x,pa)
            assert x.u(DELIVERED)==QUANTUM and x.u(READS)==1
            first_screen = frame(x,'start')[0]
            start = monotonic()
            x.key('end', True)
            x.wait(lambda:state(x,pa)[5]>=2, 'end of 1 MiB file', 360)
            elapsed = monotonic()-start
            first,want,eof,parsed,visible,epoch,active,packets,_ = state(x,pa)
            assert eof==active==1 and parsed==count and want==visible==count-11
            assert first<=visible and parsed-first<=48
            assert x.u(READS)==size//WINDOW and x.u(DELIVERED)==size and packets==size//QUANTUM
            data = x.g.memory(pa[7],4096)
            for i,s in enumerate(['Morning in Bengal','ভোরের আলো']*3+last):
                p = (visible-first+i)*80
                assert data[p+4:p+4+data[p]].decode()==s
            frame(x,'last')
            print('PASS End',parsed,'rows',packets,'packets',x.u(READS),'windows',round(elapsed,3),'seconds including QMP polling')
            x.key('home', True)
            x.wait(lambda:state(x,pa)[5]>epoch, 'return to first screen', 120)
            assert frame(x,'home')[0]==first_screen and x.u(READS)==size//WINDOW+1
            close(x)
            catalog(x,oracle)
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS Home matched first scanout, catalog, PZFS disks and TPM verified')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    run()
