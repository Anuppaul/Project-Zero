"""Host-side HTTPS test site and read-only QMP assertions for v36."""
import layout44ae6,sys
from fixture44h import origin,patch
from session44ae6 import *
from native44g import previous
from verify44e import type_in
import sign44ae6

import secrets
HTML_PAGE=b"""<html><head><link rel="stylesheet" href="/board.css"></head><body>
<header><p class="brand">Harbour</p><p class="tag">KOLKATA   /   RIVER SERVICE</p></header>
<section><p class="hint">TICKET COUNTER</p><h1 id="summary">Loading tickets</h1>
<p id="seats">Checking fare</p></section>
<article><p id="route" class="name">Route</p><p class="status" id="status">Pending</p></article>
<footer><button id="open" type="button">Add ticket</button>
<button id="all" class="light" type="button">Reset</button></footer>
<p class="note">Two tickets per order   /   Local test</p>
<script src="/board.js"></script></body></html>"""
CSS=b"""body{padding:19px;background:#f4f7fa;color:#1c3950;font-size:15px}
header,article,footer{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-bottom:12px}
.brand{font-weight:bold;font-size:21px;color:#174760}
.tag{text-align:right;color:#416986;font-size:13px;font-weight:bold}
section{background:#113e59;padding:16px;border-radius:12px;margin-bottom:12px;color:white}
.hint{color:#8ce8d9;font-size:13px;font-weight:bold;margin-bottom:5px}
h1{font-size:26px;margin-bottom:5px}
.name,.status{background:white;padding:12px;border-radius:9px;font-weight:bold;color:#1f4967}
.status{background:#d2f3e7;color:#106559}
button{background:#076b66;color:white;padding:11px;border-radius:9px;font-weight:bold;text-align:center}
.light{background:#dee8f3;color:#1e4f75}
.note{color:#526f89;font-size:13px}"""
JS=b"""'use strict';
function Fare(price){this.price=price;}
Fare.prototype.fee=3;
Fare.prototype.total=function(q){return this.price*q+this.fee;};
const fare=new Fare(SEATS);
const params=new URLSearchParams('?stop=Howrah+Jetty&mode=boat');
const stop=params.get('stop');
window.count=1;
function paint(){
 const due=fare.total(window.count);
 window.document.getElementById('summary').textContent=`Tickets: ${window.count}`;
 document.getElementById('seats').textContent=`Total: Rs ${due}`;
 document.getElementById('route').textContent=stop;
 document.getElementById('status').textContent=location.hostname;
 return due;
}
window.addEventListener('load',()=>{paint();});
document.getElementById('open').addEventListener('click',()=>{
 try{if(window.count>=2){throw new Error('Limit reached');}window.count+=1;paint();}
 catch(err){document.getElementById('status').textContent=err.message;}
 finally{document.getElementById('route').textContent='Howrah Jetty - checked';}
});
document.getElementById('all').addEventListener('click',()=>{window.count=1;paint();});
"""
def site(seats):
    return {b'/':(b'text/html',HTML_PAGE),b'/board.css':(b'text/css',CSS),
            b'/board.js':(b'text/javascript',JS.replace(b'SEATS',str(seats).encode()))}
def run(out):
    out.mkdir()
    seats=secrets.randbelow(39)+12
    expected=f'Total: Rs {seats+3}'.encode()
    assert expected not in HTML_PAGE+JS and b'Tickets: 1' not in HTML_PAGE+JS
    with origin(site(seats)) as (port,requests):
        signed=sign44ae6.verify(sign44ae6.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44ae6,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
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
                def view(label,n,route,state):
                    count=f'Tickets: {n}'.encode()
                    total=f'Total: Rs {seats*n+3}'.encode()
                    for item in (count,route,state,total):painted(item)
                    assert paths()==[b'/',b'/board.css',b'/board.js']
                    print('PASS',label,count,route,state,total)
                    b.capture(label)
                view('start',1,b'Howrah Jetty',b'atlas.test')
                click(b'Add ticket')
                view('updated',2,b'Howrah Jetty - checked',b'atlas.test')
                click(b'Add ticket')
                view('error',2,b'Howrah Jetty - checked',b'Limit reached')
                click(b'Reset')
                view('reset',1,b'Howrah Jetty',b'atlas.test')
                assert b'checked' not in commands() and b'Limit reached' not in commands()
                print('PASS price',seats,'three clicks without refetch')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS ticket guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
