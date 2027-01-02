"""Private TLS peer verifies every uploaded byte from the running guest."""
from pair44af1 import *
import hashlib
from extent44af1 import NET_COUNT
from layout44af1 import SCAN,BUSY,UPLOAD
DATA=(b'0123456789/Zero-network-payload-XyZ.'*5000)[:131071]
CONTENT=DATA*8+b'Done-now'
DOCUMENT=PAGE[:PAGE.index(b'<section>')]+b'''<section><h1>Archive transfer</h1><p id="state">Reading</p></section>
<article><p id="clock">Waiting</p><p id="route">Uploading</p></article>
<script>
async function archive(){
 const response=await fetch("/source");
 const block=await response.text();
 document.getElementById("state").textContent="Sending 1 MiB";
 const result=await fetch("/store",{method:"POST",body:new Blob([block,block,block,block,block,block,block,block,"Done-now"])});
 const msg=await result.text();
 document.getElementById("state").textContent="1 MiB uploaded";
 document.getElementById("route").textContent=msg;
}
archive();
fetch("/health").then(r=>r.text()).then(t=>{document.getElementById("clock").textContent=t;});
</script></body>'''
def run(out):
    out.mkdir()
    site={b'/':(b'text/html',DOCUMENT),b'/source':(b'text/plain',DATA),
          b'/health':(b'text/plain',b'Service online'),b'/store':(b'text/plain',b'Archive received')}
    with twin(site) as (_,requests):
        signed=sign44af1.verify(sign44af1.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44af1,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                def raw():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                def paths():return [r.split()[1] for _,_,r in requests]
                print('Home',type_in(b,'atlas.test'))
                start=time.monotonic()
                for i in range(420):
                    data=raw()
                    if b'Archive received' in data:break
                    state=x.u(HEAP_PHYS+PENDING-METADATA)
                    if i%8==0:
                        print('Transfer',i,paths(),state,x.u(NET_COUNT),x.u(previous.PHYSICAL+SCAN+UPLOAD+8),[data[k+40:k+62].split(bytes(1))[0] for k in range(0,min(1536,len(data)),128)])
                    if not state and i>4:raise AssertionError('queue drained before receipt')
                    time.sleep(1)
                else:raise TimeoutError(paths())
                assert b'1 MiB uploaded' in data and b'Service online' in data and len(requests)==4 and set(paths())==set(site)
                req=next(r for _,_,r in requests if r.startswith(b'POST /store '))
                header,body=req.split(b'\r\n\r\n',1)
                assert b'Content-Length: %d'%len(CONTENT) in header.split(b'\r\n')
                assert body==CONTENT and len(body)==1048576
                print('PASS multi-record TLS upload',len(body),'bytes SHA256',hashlib.sha256(body).hexdigest(),'elapsed seconds',round(time.monotonic()-start,2))
                assert not x.u(NET_COUNT)
                b.capture('upload')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS upload guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
