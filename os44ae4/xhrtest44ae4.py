"""QEMU guest, native API events and byte-exact private TLS upload."""
from pair44ae4 import *
from extent44ae4 import NET_COUNT
from xhr44ae4 import OBJECT_X
import hashlib,re
PART=b'0123456789ABCDEF'*512
DATA=PART*6+bytes([0,1,10,13,255])
SCRIPT=b'''
const chunk="CHUNK";
const blob=new Blob([chunk,chunk,chunk,chunk,chunk,chunk,new Uint8Array([0,1,10,13,255])],{type:"application/octet-stream"});
const file=new File([blob],"route.bin",{type:"application/octet-stream",lastModified:217});
const piece=file.slice(0,8,"text/plain");
const reader=new FileReader();
reader.onload=(e)=>{document.getElementById("read").textContent=e.target.result;};
reader.readAsText(piece);
const xhr=new XMLHttpRequest();
xhr.open("POST","/put",true);
let hits=0;
xhr.upload.addEventListener("progress",(e)=>{
 hits++;
 document.getElementById("loaded").textContent=e.loaded;
 document.getElementById("total").textContent=e.total;
});
xhr.upload.onload=()=>{document.getElementById("state").textContent="Waiting for receipt";};
xhr.onload=()=>{
 document.getElementById("state").textContent=xhr.responseText;
 document.getElementById("count").textContent=hits;
};
xhr.onerror=()=>{document.getElementById("state").textContent="Upload failed";};
xhr.send(file);
'''.replace(b'CHUNK',PART)
DESK=PAGE[:PAGE.index(b'<section>')]+b'''<section><h1>Route archive</h1><p id="state">Sending route.bin</p></section>
<article><p>Uploaded bytes</p><p id="loaded">0</p></article>
<article><p>Total bytes</p><p id="total">Pending</p></article>
<article><p>File preview</p><p id="read">Reading</p></article>
<article><p>Progress events</p><p id="count">Counting</p></article>
<script>'''+SCRIPT+b'</script></body>'
def run(out):
    out.mkdir()
    hold=threading.Event()
    def receive(peer):
        assert hold.wait(110)
        peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 13\r\nConnection: close\r\n\r\nArchive saved')
    print('Disposable signed build for a private direct TLS origin')
    with twin({b'/desk':(b'text/html',DESK),b'/put':receive}) as (_,requests):
        signed=sign44ae4.verify(sign44ae4.issue())
        with patch.object(sign44ae4,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                print('Desk',type_in(b,'atlas.test/desk'))
                def text():
                    data=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                    return [data[k+40:k+104].split(bytes(1))[0] for k in range(0,len(data),128) if data[k+40]]
                levels=[]
                try:
                    for i in range(600):
                        rows=text()
                        if i%30==0:print('Page',rows,x.u(NET_COUNT),len(requests))
                        assert b'Upload failed' not in rows
                        if b'49157' in rows:
                            n=int(rows[rows.index(b'Uploaded bytes')+1])
                            if not levels or levels[-1]!=n:
                                assert not levels or levels[-1]<n<=len(DATA)
                                levels.append(n)
                                print('Progress',n,len(DATA))
                                if n<len(DATA) and not (out/'sending.png').exists():b.capture('sending')
                        if len(requests)==2 and b'Waiting for receipt' in rows:break
                        time.sleep(.1)
                    else:raise TimeoutError(rows)
                    assert len(levels)>=2 and levels[-1]==len(DATA) and b'01234567' in rows
                    assert b'Archive saved' not in rows and x.u(NET_COUNT)>0
                    b.capture('pending')
                    header,body=requests[1][2].split(b'\r\n\r\n',1)
                    assert header.startswith(b'POST /put HTTP/1.1\r\n') and b'Content-Type: application/octet-stream' in header
                    assert b'Content-Length: 49157' in header and body==DATA
                    print('PASS FileReader slice, independent loaded and total, upload load before response')
                    print('PASS exact binary XHR',len(body),hashlib.sha256(body).hexdigest())
                finally:hold.set()
                x.wait(lambda:b'Archive saved' in text(),'onload',45)
                rows=text()
                print('Result',rows)
                n=int(rows[rows.index(b'Progress events')+1])
                assert n>=len(levels) and not x.u(NET_COUNT)
                assert x.u(HEAP_PHYS+OBJECT_X-METADATA+120)==4 and x.u(HEAP_PHYS+OBJECT_X-METADATA+124)==200
                b.capture('receipt')
                print('PASS XMLHttpRequest DONE, HTTP 200, responseText and native events',n)
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS XHR guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
