"""Host-side HTTPS test site and read-only QMP assertions for v34."""
import layout44ae4,sys
from fixture44h import patch
from pair44ae4 import twin
from layout44ae4 import CSP,MODULE_N,MODULE_RUNS
from session44ae4 import *
from native44g import previous
from verify44e import type_in
import sign44ae4

import secrets
from atlas44ae4 import CSS
from layout44ae4 import LIFE,SCAN,PASSIVE,METADATA
from extent44ae4 import HEAP_PHYS
HTML_PAGE=b"""<html><head><link rel="stylesheet" href="/board.css"></head><body>
<header><p class="brand">Riverline</p><p class="tag">KOLKATA   /   EVENING FERRY</p></header>
<section><p class="hint">FERRY TICKETS</p><h1 id="summary">Checking timetable</h1>
<p id="seats">Loading availability</p></section>
<article><p class="name" id="route">Waiting</p><p class="status" id="status">Connecting</p></article>
<footer><button id="open" type="button">Two tickets</button>
<button id="all" class="light" type="button">One ticket</button></footer>
<p class="note">Private HTTPS demonstration   /   Sample fares</p>
<script nonce="TOKEN">window.count=1;</script>
<script nonce="Mismatch">window.count=9;</script>
<script>window.count=8;</script>
<script type="module" nonce="TOKEN">
import {price} from "/fare.js";
function paint(){
 const due=price*window.count;
 document.getElementById("summary").textContent="Howrah to Belur";
 document.getElementById("seats").textContent=`Passengers: ${window.count}`;
 document.getElementById("route").textContent=`Total fare: Rs ${due}`;
 document.getElementById("status").textContent=document.domain;
 return due;
}
paint();
document.getElementById("open").addEventListener("click",()=>{window.count=2;paint();});
document.getElementById("all").addEventListener("click",()=>{window.count=1;paint();});
</script>
<script type="module" src="/details.js"></script>
</body></html>"""
def site(rate):
    nonce=secrets.token_urlsafe(16).encode()
    policy=b"script-src 'self' 'nonce-"+nonce+b"'"
    return policy,{b'/':(b'text/html',HTML_PAGE.replace(b'TOKEN',nonce)),b'/board.css':(b'text/css',CSS),
                   b'/details.js':(b'text/javascript',b'import {price} from "/fare.js";window.rate=price;'),
                   b'/fare.js':(b'text/javascript',b'export const price=%d;'%rate)}

def run(out):
    out.mkdir()
    rate=secrets.randbelow(39)+12
    policy,assets=site(rate)
    page=assets[b'/'][1]
    def home(peer):
        peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Security-Policy: '+policy+
                     b'\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%len(page)+page)
    assets[b'/']=home
    with twin(assets) as (port,requests):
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
                print('Initial',b.web(),paths(),rate)
                area=previous.PHYSICAL+SCAN
                marks=tuple(x.u(HEAP_PHYS+LIFE-METADATA+i*4) for i in range(7))
                counts=tuple(x.u(HEAP_PHYS+CSP-METADATA+i*4) for i in range(6))
                graph=(x.u(area+MODULE_N),x.u(area+MODULE_RUNS))
                print('Lifecycle',marks,'passive',x.u(area+PASSIVE),'policy',counts,'modules',graph)
                assert b.web()[3]==10 and address()==b'https://atlas.test/'
                assert not x.u(area+PASSIVE) and marks[0]==2 and marks[2:]==(2,1,0,2,2)
                assert counts==(1,2,1,1,2,2) and graph==(3,3)
                def view(label,count):
                    items=[b'Howrah to Belur',f'Total fare: Rs {rate*count}'.encode(),b'atlas.test',
                           f'Passengers: {count}'.encode()]
                    for item in items:painted(item)
                    assert sorted(paths())==sorted(assets)
                    print('PASS',label,*items)
                    b.capture(label)
                view('start',1)
                click(b'Two tickets')
                view('added',2)
                click(b'One ticket')
                view('reset',1)
                print('PASS fare',rate,'two clicks without refetch')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS lifecycle guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
