"""QMP regression for deferred GET, content checks and authority withdrawal."""
from pair44ae4 import twin as origin
from interactive44ae4 import (Session,patch,sign44ae4,machine,lab,rig,install,
                            launch,catalog,close,type_in,previous,struct)
from extent44ae4 import HEAP_PHYS
from layout44ae4 import METADATA,PENDING
import time

PAGE=b"""<body><p id="a">First</p><p id="b">Second</p>
<p id="c">Third</p><p id="d">Fourth</p><p id="e">Validation</p>
<button id="get">Refresh</button><button id="bad">Undo</button>
<script>
let count=0;
fetch("/json").then(r=>r.text()).then(data=>{document.getElementById("a").textContent=data;});
fetch("/invalid").then(r=>r.text()).catch(e=>{document.getElementById("b").textContent="MIME refused";});
fetch("/long").then(r=>r.text()).then(t=>{document.getElementById("c").textContent="Length "+t.length;});
fetch("/ok").then(r=>{document.getElementById("d").textContent="Status "+r.status;});
fetch("/broken").then(r=>r.json()).catch(e=>{document.getElementById("e").textContent=e;});
document.getElementById("get").addEventListener("click",()=>{
 fetch("/restricted").then(r=>r.text()).then(data=>{document.getElementById("d").textContent=data;})
 .catch(()=>{document.getElementById("d").textContent="Denied "+count;});
});
document.getElementById("bad").addEventListener("click",()=>{
 setTimeout(()=>{count=7;document.getElementById("d").textContent="Invalid";count=1/0;},10);
});
</script></body>"""
def run():
    responses={b'/':(b'text/html',PAGE),b'/json':(b'application/json',b'{"fare":24}'),
               b'/invalid':(b'text/html',b'<p>Wrong type</p>'),
               b'/long':(b'text/plain',b'z'*65536),b'/ok':(b'text/plain',b'Valid'),
               b'/broken':(b'application/json',b'{"oops":[1,]}'),b'/restricted':(b'text/plain',b'Granted again')}
    with origin(responses) as (_,requests):
        signed=sign44ae4.verify(sign44ae4.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44ae4,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg))
                def toggle():
                    x.key('f1');x.key('f2');x.key('esc')
                def paths():return [request.split()[1] for _,_,request in requests]
                def pending():return x.u(HEAP_PHYS+PENDING-METADATA)
                def commands():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                def click(label):
                    raw=commands()
                    i=next(i for i in range(0,len(raw),128) if raw[i+40:].startswith(label))
                    left,top=struct.unpack_from('<II',raw,i+4)
                    b.click(left+9,top+74)
                def wait_for(token):
                    for i in range(210):
                        raw=commands()
                        if token in raw and pending()==0:return
                        if i%15==0:print('Waiting',token,paths(),pending(),b.web(),[raw[k+40:k+72].split(bytes(1))[0] for k in range(0,len(raw),128)])
                        time.sleep(1)
                    raise TimeoutError(token)
                toggle()
                assert type_in(b,'atlas.test')[3]==10
                wait_for(b'Status 200')
                assert sorted(paths())==[b'/',b'/broken',b'/invalid',b'/json',b'/long',b'/ok'],paths()
                assert all(s in commands() for s in [b'{"fare":24}',b'MIME refused',b'Length 65536',b'SyntaxError'])
                print('PASS five queued GETs, JSON text, MIME refusal, 65536-byte text, status 200 and malformed JSON recovery')
                click(b'Undo')
                x.wait(lambda:pending()==0 and b.web()[3]==1,'failed timer rollback',30)
                assert b'Invalid' not in commands() and b'Status 200' in commands()
                print('PASS failed timer rolled back without replay')
                toggle();click(b'Refresh')
                wait_for(b'Denied 0')
                assert len(paths())==6 and b'Granted again' not in commands()
                print('PASS denied after network revocation with no origin request and restored count')
                toggle();click(b'Refresh')
                wait_for(b'Granted again')
                assert len(paths())==7 and paths()[-1]==b'/restricted'
                print('PASS same document after network regrant')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS queue guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
