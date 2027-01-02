"""Offline media error after a real install. Retain the TPM and signed head."""
from lab44af1 import machine,lab,rig,v,catalog,install,HEAD,BANK,IDENT,sha,audit

def check():
    with machine({}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            m.raw=x.g.disk.read_bytes()
        bank=oracle.row(oracle.index(IDENT))[5]
        end=(BANK+512*bank)*512+len(pkg)-HEAD
        disk=bytearray(m.raw)
        assert disk[end-len(pkg)+HEAD:end]==pkg[HEAD:]
        disk[end-1]^=1
        m.raw=bytes(disk)
        (m.path/'work.img').write_bytes(m.raw)
        (m.path/'nv.img').write_bytes(v.dist.media([]))
        with v.reboot(m) as x:
            for k in ('f1','down','down','ret'):x.key(k)
            x.wait(lambda:rig.ui(x)[2]==b'Request failed','launcher rejected damaged record')
            assert x.u(rig.U+184)==0xffffffb6 and x.u(lab.LIVE)==0
            print('Launch outcome',rig.ui(x),x.u(rig.U+184))
            x.stop()
            assert not x.u(audit.pool(2)) and not x.u(lab.LIVE+512)
            assert not any(audit.m.arena(x.g,x.p)[1:64]+audit.m.arena(x.g,x.p)[64:96])
            assert x.g.disk.read_bytes()==m.raw
            x.start()
        assert lab.m.nv(m.state)==oracle.digest()
        print('PASS altered installed extension, no executable pages and unchanged TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
