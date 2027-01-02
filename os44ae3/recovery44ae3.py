"""Withdraw a live grant from two pending sockets and exercise callback recovery."""
from pair44ae3 import (twin,Session,patch,sign44ae3,machine,lab,rig,install,
                     launch,catalog,close,type_in,previous,threading,time)
from extent44ae3 import HEAP_PHYS,METADATA,PENDING,SCAN,BUSY,NET2

PAGE=b"""<body><p id="a">First</p><p id="b">Second</p>
<p id="c">Ready</p><button id="retry">Retry</button>
<script>
let counter=0;
fetch("/a").then(r=>r.text()).catch(e=>{document.getElementById("a").textContent="A cancelled";});
fetch("/b").then(r=>r.text()).catch(e=>{document.getElementById("b").textContent="B cancelled";});
document.getElementById("retry").addEventListener("click",()=>{
 fetch("/error").then(r=>r.body.pipeTo(new WritableStream({write(block){
   counter=11;document.getElementById("c").textContent="Wrong";counter=1/0;
 }})));
 fetch("/ok").then(r=>r.json()).then(d=>{document.getElementById("b").textContent=d.status+" "+counter;});
});
</script></body>"""
def run():
    pending=[threading.Event(),threading.Event()]
    done=threading.Event()
    def hold(i):
        def respond(peer):
            pending[i].set()
            if not done.wait(180):raise TimeoutError("grant withdrawal")
            peer.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 3\r\n\r\nold")
        return respond
    site={b'/':(b'text/html',PAGE),b'/a':hold(0),b'/b':hold(1),
          b'/error':(b'text/plain',b'x'*4096),b'/ok':(b'application/json',b'{"status":"Restored"}')}
    with twin(site) as (_,requests):
        signed=sign44ae3.verify(sign44ae3.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44ae3,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg))
                def toggle():
                    x.key('f1');x.key('f2');x.key('esc')
                def commands():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                def state():return x.u(HEAP_PHYS+PENDING-METADATA),x.u(previous.PHYSICAL+SCAN+BUSY)
                def wait_for(*labels):
                    for i in range(150):
                        raw=commands()
                        if state()==(0,0) and all(label in raw for label in labels):return
                        if not i%15:print('Waiting',state(),[raw[k+40:k+64].split(bytes(1))[0] for k in range(0,len(raw),128)])
                        time.sleep(1)
                    raise TimeoutError(labels)
                toggle()
                assert type_in(b,'atlas.test')[3]==10
                try:
                    assert all(ev.wait(120) for ev in pending)
                    assert state()==(2,3)
                    toggle()
                    assert not any(x.g.memory(x.p+NET2,0x3000))
                    wait_for(b'A cancelled',b'B cancelled')
                    print('PASS revoked two pending responses before release, both lanes free and secondary ring cleared')
                finally:done.set()
                toggle()
                raw=commands()
                import struct
                i=next(i for i in range(0,len(raw),128) if raw[i+40:].startswith(b'Retry'))
                left,top=struct.unpack_from('<II',raw,i+4)
                b.click(left+9,top+74,False)
                wait_for(b'Restored 0',b'Ready')
                assert b'Wrong' not in commands()
                assert sorted(r.split()[1] for _,_,r in requests)==sorted(site)
                print('PASS regranted two requests, failed sink rolled back, sibling JSON completed')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS recovery guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
