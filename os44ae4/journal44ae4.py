"""Host-side HTTPS test site and read-only QMP assertions for v34."""
import layout44ae4,sys
from fixture44h import origin,patch
from session44ae4 import *
from native44g import previous
from verify44e import type_in
import sign44ae4

target=b'/articles/'+b'field-'*9+b'notes?one=1&two=2'
def site():
    page=b"""<title>Field journal</title><script nonce="xyz">(() => { throw 1 })()</script>
    <body><p>Latest articles</p><img src="/unused"><a href="https://www.atlas.test"""+target.replace(b'&',b'&amp;')+b"""">Go to notes</a></body>"""
    return {b'/':(b'text/html',page),target:(b'text/html',b'<body><p id="out">loading</p><script>document.getElementById("out").textContent="Notes loaded";</script></body>')}
def run(out):
    out.mkdir()
    with origin(site()) as (port,requests):
        signed=sign44ae4.verify(sign44ae4.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44ae4,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                def commands():
                    return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                def painted(token):
                    x.wait(lambda:token in commands(),'visible '+repr(token),10)
                    assert token in commands()
                def paths():return [r.split()[1] for _,_,r in requests]
                def click(label):
                    raw=commands()
                    for i in range(0,len(raw),128):
                        if raw[i+40:i+40+len(label)]!=label:continue
                        left,top=struct.unpack_from('<II',raw,i+4)
                        key=struct.unpack_from('<I',raw,i+116)[0]
                        print('Click',label,left,top,key)
                        assert 64<=key<112
                        return b.click(left+9,top+74-b.web()[6]*30)
                    raise AssertionError((label,raw[40:92]))
                def address():
                    return b.fields(0x540,'64s')[0].split(b'\0')[0]
                type_in(b,'atlas.test')
                painted(b'Go to notes')
                assert paths()==[b'/']
                b.capture('journal')
                click(b'Go to notes')
                painted(b'Notes loaded')
                assert paths()==[b'/',target]
                assert b'Host: www.atlas.test' in requests[-1][2]
                assert address()==(b'https://www.atlas.test'+target)[:63]
                b.capture('notes')
                print('PASS passive page skipped image, clicked long HTTPS URL with ampersand and ran active destination script')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS journal guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
