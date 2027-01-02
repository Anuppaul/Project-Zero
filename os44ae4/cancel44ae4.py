"""Drive Files, cancellation and explicit confirmation using only QMP keys."""
from pair44ae4 import *
from core44c import files
from extent44ae4 import NET_COUNT
from diskpost44ae4 import DATA
def run(out):
    out.mkdir()
    body=PAGE[:PAGE.index(b'<section>')]+b'<section><h1>Document delivery</h1><p>Choose a file in Zero OS</p></section></body>'
    result=b'Uploaded'
    def route(peer):
        response=result if requests[-1][2].startswith(b'POST ') else body
        mime=b'text/plain' if response==result else b'text/html'
        peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: '+mime+b'\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%len(response)+response)
    print('Disposable signed build for a private direct TLS origin')
    with twin({b'/upload':route}) as (_,requests):
        signed=sign44ae4.verify(sign44ae4.issue())
        with patch.object(sign44ae4,'release',lambda:signed),machine({'archive.bin':DATA}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                print('Home',type_in(b,'atlas.test/upload'))
                def select():
                    b.key('o')
                    x.wait(lambda:rig.ui(x)[0]==2,'Files')
                    x.key('v')
                    print('Files',rig.ui(x)[:3])
                    x.key('a')
                    print('Attach',rig.ui(x)[:3],x.u(files.SLOT),x.u(files.RECORD+200))
                    x.wait(lambda:b.fields(0x540,'7s')[0]==b'Y send ','confirm prompt',15)
                    assert b.fields(0x540,'48s')[0].split(b'\0')[0]==b'Y send archive.bin to atlas.test/upload'
                select()
                x.key('y',True)
                x.wait(lambda:x.u(files.DELIVERED)>=2048,'first read',60)
                x.key('esc',True)
                x.wait(lambda:b.fields(0x540,'14s')[0]==b'Upload stopped','stop',40)
                x.wait(lambda:not x.u(NET_COUNT) and not x.u(files.SLOT),'release',20)
                n=x.u(files.DELIVERED)
                assert 0<n<len(DATA) and len(requests)==1
                print('PASS interrupted upload, partial file read, no complete POST, grant and network released',n)
                select()
                b.key('esc')
                assert not x.u(files.SLOT) and x.u(files.DELIVERED)==n
                print('PASS picker usable after cancellation')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS cancellation, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
