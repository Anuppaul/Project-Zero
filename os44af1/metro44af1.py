"""Host-side HTTPS test site and read-only QMP assertions for v37."""
import layout44af1,sys
from fixture44h import patch
from pair44af1 import twin
from layout44af1 import CSP,DYN_N,DYN_HEAD,DYN_TAIL,DYN_RUNS,EVAL_RUNS
from session44af1 import *
from native44g import previous
from verify44e import type_in
import sign44af1

import secrets
from atlas44af1 import CSS
from layout44af1 import LIFE,SCAN,PASSIVE,METADATA
from extent44af1 import HEAP_PHYS
HTML_PAGE=b"""<html><head><link rel="stylesheet" href="/board.css"></head><body>
<header><p class="brand">CityPass</p><p class="tag">KOLKATA   /   METRO</p></header>
<section><p class="hint">DAY PASS</p><h1 id="summary">Checking route</h1>
<p id="seats">Loading availability</p></section>
<article><p class="name" id="route">Waiting</p><p class="status" id="status">Connecting</p></article>
<footer><button id="open" type="button">Two passes</button>
<button id="all" class="light" type="button">One pass</button></footer>
<p class="note">Private HTTPS demonstration   /   Sample fares</p>
<script nonce="TOKEN">
"use strict";
window.trip=window.trip || {};
window.trip.fare=window.trip.fare || {base:0};
var $n=1, fee=0;
(function(){var skip=false;(function(){/* } */skip&&unused();}).call(this);})();
const bad=document.createElement("script");
bad.nonce="wrong";
bad.src="/denied.js";
document.head.appendChild(bad);
const setup=document.createElement("script");
setup.nonce="TOKEN";
setup.text="fee=2;";
document.body.appendChild(setup);
const pricing=document.createElement("script");
pricing.src="/price.js";
pricing.nonce="TOKEN";
pricing.onload=()=>{window.trip.ok=1;};
document.head.appendChild(pricing);
const scale=rate=>qty=>qty*rate;
const singles=scale(1);
const doubles=scale(2);
const service=(x)=>((x<<1)^3)-5;
const fares={one:singles,two:doubles};
function paint(){
 let subtotal=0;
 if($n===1){subtotal=fares.one(window.trip.fare.base);}else{subtotal=fares.two(window.trip.fare.base);}
 const amount=subtotal+service(fee);
 document.getElementById("summary").textContent="Esplanade to Howrah";
 document.getElementById("seats").textContent=`Passengers: ${$n}`;
 document.getElementById("route").textContent=`Total: Rs ${amount}`;
 document.getElementById("status").textContent="Service fee included";
 return amount;
}
window.onload=()=>{if(window.trip.ok===1){paint();}};
document.getElementById("open").addEventListener("click",()=>{$n=2;paint();});
document.getElementById("all").addEventListener("click",()=>{$n=1;paint();});
</script>
</body></html>"""
CSS=CSS.replace(b'#113e59',b'#372661').replace(b'#076b66',b'#6244ba').replace(b'#8ce8d9',b'#e0ccff')
def site(rate):
    nonce=secrets.token_urlsafe(16).encode()
    policy=b"script-src 'nonce-"+nonce+b"'"
    return policy,{b'/':(b'text/html',HTML_PAGE.replace(b'TOKEN',nonce)),b'/board.css':(b'text/css',CSS),
                   b'/price.js':(b'text/javascript',b'window.trip.fare.base=%d;'%rate),
                   b'/denied.js':(b'text/javascript',b'fee=99;')}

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
        signed=sign44af1.verify(sign44af1.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44af1,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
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
                graph=tuple(x.u(area+k) for k in (DYN_N,DYN_HEAD,DYN_TAIL,DYN_RUNS,EVAL_RUNS))
                print('Lifecycle',marks,'passive',x.u(area+PASSIVE),'policy',counts,'dynamic',graph)
                assert b.web()[3]==10 and address()==b'https://atlas.test/'
                assert not x.u(area+PASSIVE) and marks[0]==2 and marks[2:]==(0,1,0,0,0)
                assert counts==(1,2,0,1,3,1) and graph==(3,1,1,2,0)
                def view(label,count):
                    items=[b'Esplanade to Howrah',f'Total: Rs {rate*count+2}'.encode(),b'Service fee included',
                           f'Passengers: {count}'.encode()]
                    for item in items:painted(item)
                    assert paths()==[b'/',b'/board.css',b'/price.js']
                    print('PASS',label,*items)
                    metrics=tuple(x.u(area+layout44af1.ZN+i*4) for i in range(4))
                    visits={'start':1,'added':2,'reset':3}[label]
                    print('ZNBEE',label,metrics)
                    assert metrics==(2,2,visits,visits)
                    b.capture(label)
                view('start',1)
                click(b'Two passes')
                view('added',2)
                click(b'One pass')
                view('reset',1)
                print('PASS fare',rate,'two clicks without refetch')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS lifecycle guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
