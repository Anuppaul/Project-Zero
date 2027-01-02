"""Follow a live search result through explicit provider confirmation."""
from verify44af1 import *
from layout44af1 import PASSIVE

def run(out):
    out.mkdir()
    with machine({}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            area=previous.PHYSICAL+SCAN
            x.key('f1');x.key('f2');x.key('esc')
            def read(k):return x.u(area+k)
            def rows():
                data=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                return [(data[i+40:i+116].split(bytes(1))[0],*struct.unpack_from('<2I',data,i+4),struct.unpack_from('<I',data,i+116)[0]) for i in range(0,len(data),128) if data[i+40]]
            def page(label,url,visible,mode):
                addr=b.fields(0x540,'64s')[0].split(bytes(1))[0]
                n=read(RECEIVED)
                print('VIEWPORT',label,addr[:35],b.web(),read(MODE),read(ERROR),n)
                b.capture(label)
                print("Transfer",label,"stage",read(STAGE),"wire",read(WIRE_BYTES),"payload",read(BODY_BYTES),"used",read(USED),"passive",read(PASSIVE))
                assert (addr.startswith(url) if mode==2 else addr==url) and b.web()[3]==10
                assert read(MODE)==mode and read(ERROR)==0 and read(WIRE_BYTES)>=n>0 and not read(PARTIAL_VIEW)
                assert x.g.memory(x.p+area+HTTP,13)==b'HTTP/1.1 200 '
                print('Visible',rows()[:12])
                assert any(visible in r[0] for r in rows())
                print('PASS',label,'HTTP 200, visible',visible,'bytes',n)
            def click(text):
                left,top=next((x,y) for t,x,y,i in rows() if t==text and i>=16)
                assert top<330
                b.click(left+8,top+74)
            b.key('l')
            for c in 'example domain':b.key('spc' if c==' ' else c)
            b.key('ret')
            page('results',b'https://search.brave.com/search?q=example%20domain',b'Example Domains',1)
            click(b'Example Domains')
            page('destination',b'https://search.brave.com/go/v1/',b'https://www.iana.org/help/example-domains',2)
            click(b'https://www.iana.org/help/example-domains')
            page('opened',b'https://www.iana.org/help/example-domains',b'Example Domains',0)
            assert any(b'documentation' in t for t,_,_,_ in rows())
            close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS browser teardown, media and TPM')
if __name__=='__main__':run(Path(sys.argv[1]))
