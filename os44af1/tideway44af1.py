"""Host-side HTTPS test site and read-only QMP assertions for v37."""
import layout44af1,sys
from fixture44h import origin,patch
from session44af1 import *
from native44g import previous
from verify44e import type_in
import sign44af1

import secrets
HTML_PAGE=b"""<html><head><link rel="stylesheet" href="/board.css"></head><body>
<header><p class="brand">Tideway</p><p class="tag">KOLKATA   /   RIVER SERVICE</p></header>
<section><p class="hint">FERRY SCHEDULE</p><h1 id="summary">Reading timetable</h1>
<p id="seats">Calculating capacity</p></section>
<article><p id="route" class="name">Route</p><p class="status" id="status">Pending</p></article>
<footer><button id="open" type="button">Available only</button>
<button id="all" class="light" type="button">All departures</button></footer>
<p class="note">Test timetable   /   Local demonstration</p>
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
/* The caller selects a minimum seat count. */
const trips=[{stop:'Belur',seats:0},{stop:'Howrah',seats:SEATS},{stop:'Bally',seats:9},{stop:'Bandel',seats:0}];
function paint(minimum){
 const rows=trips.filter(item=>item.seats>=minimum);
 const total=rows.map(item=>item.seats).reduce((sum,n)=>sum+n,0);
 let check=0;
 for(const item of rows){check+=item.seats;}
 if(check!==total){return 0;}
 const full=rows.some(t=>t.seats===0);
 document.getElementById('summary').textContent=`${rows.length} departures`;
 document.getElementById('seats').textContent=`${total} seats remaining`;
 document.getElementById('route').textContent=`First stop: ${rows[0].stop}`;
 if(full){document.getElementById('status').textContent='Includes sold out';}
 else{document.getElementById('status').textContent='Seats on every sailing';}
 return total;
}
document.addEventListener('DOMContentLoaded',()=>{paint(0);});
document.getElementById('open').addEventListener('click',()=>{paint(1);});
document.getElementById('all').addEventListener('click',()=>{paint(0);});
"""
def site(seats):
    return {b'/':(b'text/html',HTML_PAGE),b'/board.css':(b'text/css',CSS),
            b'/board.js':(b'text/javascript',JS.replace(b'SEATS',str(seats).encode()))}
def run(out):
    out.mkdir()
    seats=secrets.randbelow(39)+12
    expected=f'{seats+9} seats remaining'.encode()
    assert expected not in HTML_PAGE+JS and b'First stop: Howrah' not in HTML_PAGE+JS
    with origin(site(seats)) as (port,requests):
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
                print('Initial',b.web(),paths(),expected)
                assert b.web()[3]==10 and address()==b'https://atlas.test/'
                def view(label,count,route,state):
                    for item in (count,route,state,expected):painted(item)
                    assert paths()==[b'/',b'/board.css',b'/board.js']
                    print('PASS',label,count,route,state,expected)
                    b.capture(label)
                view('departures',b'4 departures',b'First stop: Belur',b'Includes sold out')
                click(b'Available only')
                view('available',b'2 departures',b'First stop: Howrah',b'Seats on every sailing')
                click(b'All departures')
                view('restored',b'4 departures',b'First stop: Belur',b'Includes sold out')
                print('PASS external script, lexical filter, map and reduce, for-of, template text and two clicks without refetch')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS timetable guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
