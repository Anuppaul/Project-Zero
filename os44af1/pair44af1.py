"""Real QMP interactions with the asynchronous application on a private TLS origin."""
from interactive44af1 import *
import threading,time
from extent44af1 import HEAP_PHYS,abi
from layout44af1 import TASKS,METADATA,FIRST,ACTIVE,PENDING,SERIAL

from fixture44h import hierarchy,ssl,socket,ipaddress,authority44g,native44g,contextmanager,tempfile,serialization
@contextmanager
def twin(site):
    policy,issuer,key,leaf=hierarchy()
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ctx.maximum_version=ssl.TLSVersion.TLSv1_3
    ctx.num_tickets=0
    ctx.set_ecdh_curve('prime256v1')
    with tempfile.TemporaryDirectory() as path:
        f=Path(path)/'server.pem'
        pem=serialization.Encoding.PEM
        f.write_bytes(key.private_bytes(pem,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())+leaf.public_bytes(pem)+issuer.public_bytes(pem))
        ctx.load_cert_chain(f)
    requests=[]
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0));listener.listen(20);listener.settimeout(.25)
        done=threading.Event()
        def serve():
            while not done.is_set():
                try:conn,_=listener.accept()
                except TimeoutError:continue
                except OSError:return
                threading.Thread(target=service,args=(conn,),daemon=True).start()
        def service(conn):
                with conn:
                    conn.settimeout(260)
                    try:
                        with ctx.wrap_socket(conn,server_side=True) as peer:
                            data=b''
                            while b'\r\n\r\n' not in data:
                                piece=peer.recv(4096)
                                if not piece or len(data)>8192:break
                                data+=piece
                            if not data:return
                            header,_,body=data.partition(b"\r\n\r\n")
                            length=next((int(k.split(b":")[1]) for k in header.lower().split(b"\r\n") if k.startswith(b"content-length:")),0)
                            body=bytearray(body)
                            while len(body)<length:
                                piece=peer.recv(4096)
                                if not piece:return
                                body.extend(piece)
                            data=header+b"\r\n\r\n"+body
                            requests.append((peer.version(),peer.cipher()[0],data))
                            path=data.split(b' ')[1]
                            if callable(site[path]):
                                site[path](peer)
                                peer.settimeout(.5)
                                peer.unwrap()
                                return
                            mime,page=site[path]
                            print('Origin',peer.version(),peer.cipher()[0],data.split(b'\r\n')[:2],len(page))
                            peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: %s\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%(mime,len(page))+page)
                            peer.settimeout(.25)
                            peer.unwrap()
                    except OSError:pass
        t=threading.Thread(target=serve,daemon=True);t.start()
        try:
            with patch.object(native44g,"origin_ipv4",ipaddress.IPv4Address("10.0.2.2")),patch.object(authority44g,'ANCHORS',policy),patch.object(native44g,'direct_port',listener.getsockname()[1]):
                yield listener.getsockname()[1],requests
        finally:
            done.set()
            listener.close()
            t.join(.5)
PAGE=b"""<style>
body{padding:18px;background:#f3f6fa;color:#1b3554;font-size:15px}
header{display:grid;grid-template-columns:2fr 1fr;margin-bottom:12px}
.brand{font-size:21px;font-weight:bold;color:#163e62}
.tag{text-align:right;font-weight:bold;color:#16725f}
section{background:#154664;padding:17px;border-radius:10px;color:white;margin-bottom:12px}
h1{font-size:26px;margin-bottom:7px}
article{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px}
article p{padding:15px;background:#d7eeec;border-radius:8px;color:#115d55;font-weight:bold}
#clock{background:#e2eafb;color:#244798}
button{padding:12px;color:white;background:#265bc4;border-radius:8px;text-align:center;font-weight:bold}
footer{padding:10px;color:#486078}
</style><body><header><p class="brand">Delta Atlas</p><p class="tag">RIVER SERVICE</p></header>
<section><h1>River departures</h1><p id="state">Updating</p></section>
<article><p id="route">Waiting</p><p id="clock">Fetching</p></article>
<script>
let n=0;
let sample=0;
fetch("/slow").then(r=>r.body.pipeTo(new WritableStream({write(chunk){
 n+=chunk.byteLength;
 sample+=chunk.at(-1);
 document.getElementById("route").textContent="Received "+n;
}}))).then(()=>{document.getElementById("state").textContent="Download complete";});
async function schedule(){
 const offset=await Promise.resolve(3);
 const response=await fetch("/fast");
 const board=await response.json();
 const saved=JSON.stringify(board.stops[1]);
 const stop=JSON.parse(saved);
 const cost=stop.fare+offset;
 document.getElementById("clock").textContent=stop.name+"   /   Rs "+cost;
}
schedule();
</script></body>"""
def run(out):
    out.mkdir()
    release=threading.Event()
    waiting=threading.Event()
    def slow(peer):
        peer.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n400\r\n"+b"x"*1024+b"\r\n")
        waiting.set()
        if not release.wait(170):raise TimeoutError("missing concurrent repaint")
        for _ in range(128):peer.sendall(b"2000\r\n"+b"b"*8192+b"\r\n")
        peer.sendall(b"0\r\n\r\n")
    class Coordinated(dict):
        def __getitem__(self,key):
            if key==b'/fast' and not waiting.wait(60):
                raise TimeoutError('no first request')
            return super().__getitem__(key)
    site={b"/":(b"text/html",PAGE),b"/slow":slow,b"/fast":(b"application/json",b'{"stops":[null,{"name":"Belur","fare":21}],"info":"'+b'B'*8192+b'"}')}
    with twin(Coordinated(site)) as (port,requests):
        signed=sign44af1.verify(sign44af1.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44af1,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                def commands():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                def paths():return [r.split()[1] for _,_,r in requests]
                def queue():return [x.u(HEAP_PHYS+k-METADATA) for k in (SERIAL,ACTIVE,PENDING,FIRST,FIRST+2048,FIRST+4096)]
                def wait(label):
                    for i in range(480):
                        raw=commands()
                        if label in raw:return
                        if i%10==0:print('Wait',label,paths(),queue(),b.web(),[raw[k+40:k+70].split(bytes(1))[0] for k in range(0,len(raw),128)])
                        time.sleep(1)
                    raise TimeoutError(label)
                print("Page",type_in(b,'atlas.test'))
                try:
                    assert waiting.wait(130)
                    wait(b'Belur / Rs 24')
                    wait(b'Received 1024')
                    print('PASS partial stream visible before EOF, async JSON locals and nested values')
                    b.capture('partial')
                    assert b'Download complete' not in commands()
                    print('PASS second response painted before release of first body')
                finally:release.set()
                wait(b'Download complete')
                assert b'Received 1049600' in commands()
                b.capture('finished')
                assert set(paths())==set(site) and len(requests)==3
                from layout44af1 import SCAN,VARS
                sample=x.u(previous.PHYSICAL+SCAN+VARS+24+16)
                assert sample==120+128*98,sample
                print('PASS chunked body 1049600 bytes, 129 indexed last bytes, JSON round trip')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS concurrent guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
