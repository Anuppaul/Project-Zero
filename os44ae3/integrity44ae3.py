"""Negative VM test. Corrupt only the final byte of the distribution extension."""
from lab44ae3 import machine,lab,rig,catalog,HEAD,SOURCE_LBA,sha

def check():
    with machine({}) as (m,pkg,medium,o):
        before=lab.Oracle(m.raw)
        image=bytearray(medium)
        end=SOURCE_LBA*512+len(pkg)-HEAD
        assert image[SOURCE_LBA*512:end]==pkg[HEAD:]
        image[end-1]^=1
        (m.path/'nv.img').write_bytes(image)
        with rig.live(m) as x:
            catalog(x,before)
            for key in ('f1','f4','down'):x.key(key)
            assert not x.u(rig.U+232)
            x.key('ret')
            assert x.u(rig.U+232)==0xffffffb6
            catalog(x,before)
            print('PASS valid signed head, altered extension refused before publication',sha(pkg))
        o.check()
        assert lab.m.nv(m.state)==before.digest()
        assert (m.path/'nv.img').read_bytes()==image
        print('PASS unchanged catalog, complete work disk and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
