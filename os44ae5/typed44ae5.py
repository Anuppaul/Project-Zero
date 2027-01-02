"""Typed replies delivered to real page callbacks in Zero OS."""
from pair44ae5 import *
from extent44ae5 import NET_COUNT

def desk(title,rows,script):
    return (PAGE[:PAGE.index(b'<section>')]+b'<section><h1>'+title+b'</h1><p>HTTPS response inspector</p></section>'+
        b''.join(b'<article><p>'+key+b'</p><p id="'+key+b'">Waiting</p></article>' for key in rows)+b'<script>'+script+b'</script></body>')

def exercise(out,site,expected,capture,check,banks=None):
    out.mkdir()
    print('Disposable signed build for a private direct TLS origin')
    with twin(site) as (_,requests):
        signed=sign44ae5.verify(sign44ae5.issue())
        with patch.object(sign44ae5,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                print('Desk',type_in(b,'atlas.test/desk'))
                for i in range(600):
                    raw=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                    rows=[raw[k+40:k+96].split(bytes(1))[0] for k in range(0,len(raw),128) if raw[k+40]]
                    if i%25==0:print('Visible',rows,len(requests),x.u(NET_COUNT))
                    if not x.u(NET_COUNT) and all(k in rows and rows[rows.index(k)+1]==v for k,v in expected.items()):break
                    time.sleep(.25)
                else:raise TimeoutError(rows)
                print('Results',rows)
                check([r[2] for r in requests])
                b.capture(capture)
                close(x)
                if banks is not None:
                    from extent44ae5 import STORE_LBA
                    start=512*STORE_LBA
                    assert len(banks)==196608 and not any(oracle.raw[start:start+196608])
                    oracle.raw[start:start+196608]=banks
                catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS',capture,'guest, media and TPM')

def run(out):
    raw=bytes([0,60,38,255,13,10])
    kinds=[
        (b'arraybuffer',b'application/octet-stream',raw,b'const view=new Uint8Array(req.response);',b'view[3]',b'255'),
        (b'json',b'application/json',b'{"route":{"count":732}}',b'',b'req.response.route.count',b'732'),
        (b'document',b'text/html',b'<body><section><b>Separate tree</b></section></body>',b'',b'req.response.querySelector("b").textContent',b'Separate tree'),
        (b'blob',b'application/octet-stream',raw,b'',b'req.response.type',b'application/octet-stream'),
        (b'text',b'text/plain',b'Explicit text',b'',b'req.responseText',b'Explicit text'),
        (b'',b'text/plain',b'Default text',b'',b'req.response',b'Default text')]
    site={}
    expected={}
    script=b''
    for i,(kind,mime,data,setup,expr,result) in enumerate(kinds):
        key=kind or b'default'
        site[b'/'+key]=mime,data
        expected[key]=result
        code=b'const req=new XMLHttpRequest();req.open("GET","/'+key+b'");req.responseType="'+kind+b'";req.onload=()=>{'+setup+b'document.getElementById("'+key+b'").textContent='+expr+b';};req.send();'
        script+=code.replace(b'req',b'r%d'%i)
    site[b'/desk']=b'text/html',desk(b'Typed responses',expected,script)
    def check(requests):
        assert sorted(r.split()[1] for r in requests)==sorted(site)
        print('PASS all six XHR responseType values including nested JSON, binary octets and detached DOM')
    exercise(out,site,expected,'typed',check)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
