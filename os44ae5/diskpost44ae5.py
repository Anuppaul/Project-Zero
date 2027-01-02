"""Drive Files, cancellation and explicit confirmation using only QMP keys."""
from pair44ae5 import *
from core44c import files
import hashlib,re,random
DATA=random.Random(441).randbytes(65539)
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
        signed=sign44ae5.verify(sign44ae5.issue())
        with patch.object(sign44ae5,'release',lambda:signed),machine({'archive.bin':DATA}) as (m,pkg,medium,o):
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
                b.capture('permission')
                b.key('esc')
                assert len(requests)==1 and x.u(files.SLOT)==0 and x.u(files.DELIVERED)==0
                print('PASS cancellation with no file reads and no POST')
                select()
                x.key('y',True)
                for i in range(165):
                    if i%8==0:print('Progress',x.u(files.SLOT),x.u(files.DELIVERED),len(requests),b.web(),b.fields(0x540,'32s')[0],x.u(HEAP_PHYS+PENDING-METADATA))
                    if len(requests)==2 and b.fields(0x540,'15s')[0]==b'Upload complete':break
                    if b.fields(0x540,'14s')[0]==b'Upload stopped':raise AssertionError('POST failed')
                    time.sleep(1)
                else:raise TimeoutError('POST')
                header,payload=requests[1][2].split(b'\r\n\r\n',1)
                assert header.startswith(b'POST /upload HTTP/1.1\r\n')
                boundary=re.search(rb'multipart/form-data; boundary=([0-9A-F]{16})\r\n',header)[1]
                assert b'Content-Length: %d'%len(payload) in header.split(b'\r\n')
                assert payload==b'--'+boundary+b'\r\nContent-Disposition: form-data; name="file"; filename="archive.bin"\r\nContent-Type: application/octet-stream\r\n\r\n'+DATA+b'\r\n--'+boundary+b'--\r\n'
                assert not x.u(files.SLOT) and x.u(files.DELIVERED)==len(DATA) and x.u(files.READS)==3
                print('PASS exact multipart body, 3 PZFS windows, ticket released',len(DATA),hashlib.sha256(DATA).hexdigest())
                b.capture('delivered')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS disk upload, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
