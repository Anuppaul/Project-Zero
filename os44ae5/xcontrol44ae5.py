"""Native XMLHttpRequest events, simultaneous requests and File-valued multipart."""
from pair44ae5 import *
from extent44ae5 import NET_COUNT
import re
SCRIPT=b'''
const f=new File(["TR",new Uint8Array([0,13,10,255])],"ticket.bin",{type:"Application/Octet-Stream"});
const d=new FormData();
d.append("line","West");d.append("document",f);d.append("line","East");
const a=new XMLHttpRequest();
a.open("POST","/save");
a.addEventListener("load",function(){document.getElementById("save").textContent=a.response;});
a.send(d);
d.delete("document");
const b=new XMLHttpRequest();
b.open("GET","/check");
b.onload=()=>{document.getElementById("check").textContent=b.responseText;};
b.send();
const c=new XMLHttpRequest();
c.open("POST","/cancel");
c.onabort=()=>{document.getElementById("abort").textContent="Stopped";};
c.send("stop");c.abort();
const err=new XMLHttpRequest();
err.open("GET","/bad");
err.onload=()=>{document.getElementById("error").textContent=err.status+" "+err.responseText;};
err.send();
'''
DESK=PAGE[:PAGE.index(b'<section>')]+b'''<section><h1>Dispatch desk</h1><p>Transfer status</p></section>
<article><p>Ticket</p><p id="save">Sending</p></article>
<article><p>Network</p><p id="check">Checking</p></article>
<article><p>Cancellation</p><p id="abort">Waiting</p></article>
<article><p>Service response</p><p id="error">Testing</p></article><script>'''+SCRIPT+b'</script></body>'
def run(out):
    out.mkdir()
    print('Disposable signed build for a private direct TLS origin')
    def problem(peer):peer.sendall(b'HTTP/1.1 503 Busy\r\nContent-Type: text/plain\r\nContent-Length: 4\r\nConnection: close\r\n\r\nBusy')
    site={b'/desk':(b'text/html',DESK),b'/save':(b'text/plain',b'Saved'),b'/check':(b'text/plain',b'Online'),b'/bad':problem,b'/cancel':(b'text/plain',b'Unexpected')}
    with twin(site) as (_,requests):
        signed=sign44ae5.verify(sign44ae5.issue())
        with patch.object(sign44ae5,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                print('Desk',type_in(b,'atlas.test/desk'))
                for i in range(420):
                    raw=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                    rows=[raw[k+40:k+96].split(bytes(1))[0] for k in range(0,len(raw),128) if raw[k+40]]
                    paths=[r.split()[1] for _,_,r in requests]
                    if i%20==0:print('Visible',rows,paths,x.u(NET_COUNT))
                    assert b'/cancel' not in paths
                    if all(s in rows for s in (b'Saved',b'Online',b'Stopped',b'503 Busy')):break
                    time.sleep(.3)
                else:raise TimeoutError(rows)
                assert sorted(paths)==sorted([b'/desk',b'/save',b'/check',b'/bad']) and not x.u(NET_COUNT)
                head,body=next(raw for _,_,raw in requests if raw.startswith(b'POST /save ')).split(b'\r\n\r\n',1)
                sep=re.search(rb'multipart/form-data; boundary=([0-9A-F]{16})\r\n',head)[1]
                marker=b'--'+sep+b'\r\nContent-Disposition: form-data; name="'
                expected=marker+b'line"\r\n\r\nWest\r\n'+marker+b'document"; filename="ticket.bin"\r\nContent-Type: application/octet-stream\r\n\r\nTR\x00\r\n\xff\r\n'+marker+b'line"\r\n\r\nEast\r\n--'+sep+b'--\r\n'
                assert expected==body and b'Content-Length: %d'%len(body) in head.split(b'\r\n')
                print('PASS immutable File-valued FormData with zero, CRLF, high byte and duplicate keys',len(body))
                print('PASS GET and POST, queued abort without HTTP, HTTP 503 load and responseText and lane release')
                b.capture('dispatch')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS XHR control guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
