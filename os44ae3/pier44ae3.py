"""Host-side HTTPS test site and read-only QMP assertions for v33."""
import layout44ae3,sys
from fixture44h import origin,patch
from session44ae3 import *
from native44g import previous
from verify44e import type_in
import sign44ae3

import secrets
from atlas44ae3 import CSS
from layout44ae3 import LIFE,SCAN,PASSIVE,METADATA
from extent44ae3 import HEAP_PHYS
HTML_PAGE=b"""<html><head><link rel="stylesheet" href="/board.css"></head><body>
<header><p class="brand">Riverline</p><p class="tag">KOLKATA   /   EVENING FERRY</p></header>
<section><p class="hint">NEXT DEPARTURE</p><h1 id="summary">Checking timetable</h1>
<p id="seats">Loading availability</p></section>
<article><p class="name" id="route">Waiting</p><p class="status" id="status">Connecting</p></article>
<footer><button id="open" type="button">Reserve seat</button>
<button id="all" class="light" type="button">Release seat</button></footer>
<p class="note">Private HTTPS demonstration   /   Sample timetable</p>
<script type="application/json">{"display":"inert"}</script>
<script>
let seq=0;
let held=0;
let seats=0;
if(document.readyState==="loading"){seq=1;}
document.onreadystatechange=()=>{
 if(document.readyState==="interactive"){seq=seq*10+3;}
 if(document.readyState==="complete"){seq=seq*10+8;}
};
window.onload=()=>{
 seq=seq*10+9;
 if(seq===123456789){
  if(window.signal===7){paint();}
 }
};
document.addEventListener('DOMContentLoaded',()=>{seq=seq*10+7;});
</script>
<script defer src="/schedule.js"></script>
<script async src="/signal.js"></script>
<script src="/controls.js" defer></script>
<script>seq=seq*10+2;</script>
</body></html>"""
FIRST_JS=b"""
if(document.readyState==="interactive"){seq=seq*10+4;}
seats=COUNT;
queueMicrotask(()=>{seq=seq*10+5;});
function paint(){
 const free=seats-held;
 document.getElementById("summary").textContent="Howrah to Belur";
 document.getElementById("seats").textContent=`18:45 departure / ${free} seats available`;
 document.getElementById("route").textContent="Howrah Jetty / Pier 2";
 if(held===1){document.getElementById("status").textContent="Seat reserved";}
 else{document.getElementById("status").textContent="Boarding open";}
 return free;
}
"""
LAST_JS=b"""
seq=seq*10+6;
document.getElementById("open").addEventListener("click",()=>{held=1;paint();});
document.getElementById("all").addEventListener("click",()=>{held=0;paint();});
"""
def site(seats):
    return {b'/':(b'text/html',HTML_PAGE),b'/board.css':(b'text/css',CSS),
            b'/schedule.js':(b'text/javascript',FIRST_JS.replace(b'COUNT',str(seats).encode())),
            b'/signal.js':(b'text/javascript',b'window.signal=7;'),
            b'/controls.js':(b'text/javascript',LAST_JS)}
def run(out):
    out.mkdir()
    seats=secrets.randbelow(39)+12
    expected=f'{seats} seats available'.encode()
    assert expected not in HTML_PAGE+FIRST_JS
    with origin(site(seats)) as (port,requests):
        signed=sign44ae3.verify(sign44ae3.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44ae3,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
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
                print('Initial',b.web(),paths(),expected)
                assert b.web()[3]==10 and address()==b'https://atlas.test/'
                area=previous.PHYSICAL+SCAN
                marks=tuple(x.u(HEAP_PHYS+LIFE-METADATA+i*4) for i in range(7))
                print('Lifecycle',marks,'passive',x.u(area+PASSIVE))
                assert not x.u(area+PASSIVE) and marks==(2,0,2,2,1,2,1)
                def view(label,held,status):
                    items=[b'Howrah to Belur',b'Howrah Jetty / Pier 2',status,
                           f'18:45 departure / {seats-held} seats available'.encode()]
                    for item in items:painted(item)
                    assert paths()==list(site(seats))
                    print('PASS',label,*items)
                    b.capture(label)
                view('boarding',0,b'Boarding open')
                click(b'Reserve seat')
                view('reserved',1,b'Seat reserved')
                click(b'Release seat')
                view('released',0,b'Boarding open')
                print('PASS capacity',seats,'two clicks without refetch')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS lifecycle guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
