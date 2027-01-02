"""External live navigation probe. Record failures separately from release gates."""
from verify44ac import *
def probe(out):
    out.mkdir()
    with machine({}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            area=previous.PHYSICAL+SCAN
            x.key('f1');x.key('f2');x.key('esc')
            for host in ('www.google.com','google.com'):
                b.key('l')
                for ch in host:b.key('dot' if ch=='.' else ch)
                assert b.fields(0x230,'40s')[0].split(b'\0')[0]==host.encode()
                print('REQUEST',host)
                web=b.key('ret')
                def read(k):return x.u(area+k)
                addr=b.fields(0x540,'64s')[0].split(b'\0')[0]
                cmd=x.g.memory(x.p+previous.FROZEN,web[15]*128) if web[15] else b''
                print('RESULT',host,'UI',web[3],'error',read(ERROR),'TLS',read(STAGE),'wire',read(WIRE_BYTES),'decoded',read(BODY_BYTES),'address',addr)
                print('VISIBLE',[cmd[i+40:i+100].split(b'\0')[0] for i in range(0,min(len(cmd),1536),128)])
                b.capture(host.replace('.','-'))
                if web[3]!=10 or read(ERROR) or b'Google' not in cmd or addr!=b'https://'+host.encode()+b'/':
                    print('NOT VERIFIED',host)
                else:print('Displayed Google text on target URL. Interactive search untested.')
            close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS probe teardown, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    probe(Path(sys.argv[1]))
