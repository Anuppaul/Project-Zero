"""Private TLS regression for actual request suppression across document replacement."""
from quay44ae5 import (secrets,patch,sign44ae5,Session,lab,rig,machine,install,launch,previous,
                       SCAN,PASSIVE,HEAP_PHYS,CSP,METADATA,catalog,close,twin,type_in,Path,sys,struct)

def run(out):
    out.mkdir()
    key=secrets.token_urlsafe(18).encode()
    def response(policy,body):
        def send(peer):
            peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Security-Policy: '+policy+
                         b'\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body)
        return send
    page=b"""<style>body{padding:18px;color:#123456;font-size:18px}a{color:#3568cf}</style>
<h1>Riverline</h1><p id="status">No departure updates</p>
<a href="/closed">Evening service</a>
<script nonce="wrong" src="/early.js"></script>
<script type="module" src="/late.js"></script>
<script nonce="TOKEN" src="/board.js"></script>""".replace(b'TOKEN',key)
    second=page.split(b'<a ')[0]+b'<script nonce="'+key+b'" src="/board.js"></script>'
    script=(b'text/javascript',b'document.getElementById("status").textContent="Now boarding";')
    site={b'/':response(b"script-src 'self'; script-src-elem 'nonce-"+key+b"'",page),
          b'/early.js':script,b'/late.js':script,b'/board.js':script,
          b'/closed':response(b"script-src 'none'",second)}
    with twin(site) as (_,requests):
        signed=sign44ae5.verify(sign44ae5.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44ae5,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                def check(label,expected,paths,visible):
                    seen=[r.split()[1] for _,_,r in requests]
                    counters=tuple(x.u(HEAP_PHYS+CSP-METADATA+i*4) for i in range(6))
                    print(label,seen,counters,b.web())
                    assert b.web()[3]==10 and not x.u(previous.PHYSICAL+SCAN+PASSIVE)
                    assert seen==paths and counters==expected
                    commands=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                    assert visible in commands
                    b.capture(label)
                    return commands
                type_in(b,'atlas.test')
                data=check('morning',(1,3,0,1,1,2),[b'/',b'/board.js'],b'Now boarding')
                print('PASS matching external nonce, no transfer for wrong nonce or unmarked module')
                i=next(i for i in range(0,len(data),128) if data[i+40:].startswith(b'Evening service'))
                left,top=struct.unpack_from('<II',data,i+4)
                b.click(left+8,top+74)
                data=check('evening',(1,2,0,0,0,1),[b'/',b'/board.js',b'/closed'],b'No departure updates')
                assert b'Now boarding' not in data
                print('PASS previous nonce denied after navigation, no second fetch or execution')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS policy guest, media and TPM')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
