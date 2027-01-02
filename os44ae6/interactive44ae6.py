"""Host-side HTTPS test site and read-only QMP assertions for v36."""
import layout44ae6,sys
from fixture44h import origin,patch
from session44ae6 import *
from native44g import previous
from verify44e import type_in
import sign44ae6

STYLE=b'''<style>
body{padding:17px;background:#f2f5fb;color:#1b3453;font-size:15px}
header{display:grid;grid-template-columns:2fr 1fr;margin-bottom:10px}
.brand{font-weight:bold;font-size:20px;color:#153757}
.tag{text-align:right;color:#3965bd;font-weight:bold;font-size:13px}
section{background:#143756;padding:15px;border-radius:12px;margin-bottom:8px;color:white}
h1{font-size:26px;margin-bottom:4px}
p{font-size:15px}
form{display:grid;grid-template-columns:3fr 1fr;gap:9px;margin-bottom:8px}
input{padding:10px;background:white;border-radius:8px;color:#254763}
button{padding:10px;background:#2356cc;color:white;border-radius:8px;text-align:center;font-weight:bold}
article{display:grid;grid-template-columns:1fr 1fr 1fr;gap:9px;margin-bottom:9px}
.count{background:white;padding:10px;border-radius:8px;font-weight:bold;color:#143756}
.active{background:#d4f3ed;padding:10px;border-radius:8px;font-weight:bold;color:#126455}
#route{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-bottom:10px}
.mode{background:#dce7fc;color:#264e99;padding:8px;border-radius:8px;font-weight:bold}
.stop{background:#fff1cf;color:#774318;padding:8px;border-radius:8px;font-weight:bold}
.add{background:#0a7265}
footer{display:grid;grid-template-columns:1fr 1fr;gap:10px}
</style>'''
HEAD=b'''<html><head><link rel="stylesheet" href="/atlas.css"></head><body>
<header><p class="brand">Delta Atlas</p><p class="tag">TRIP PLANNER</p></header>'''
PAGE=HEAD+b'''<section><h1>Along the Hooghly</h1><p id="note">Choose a destination and set the length of your trip.</p></section>
<p id="loading">Loading rates</p><form method="get" action="/find"><input id="where" name="q" type="text" placeholder="Enter a destination"><button type="submit">Search</button></form>
<article><p class="count" id="days">2 days</p><button id="more" class="add" type="button">Add a day</button>
<button onclick="document.querySelector('#note').textContent='Next stop: ' + document.getElementById('where').value;">Preview</button></article>
<div id="route"></div><footer><a href="notes">Read field notes</a><a href="/about">About the atlas</a></footer>
<script src="state.js"></script></body></html>'''
SCRIPT=b"""
const trip={days:0,title:'Estimated cost: $',mode:'active',route:{stops:[{from:'Kolkata',to:'Belur'}]}};
const rates=[35,"River ferry",{step:1},true,null];
rates.push(50);
let special=rates.pop();
while(trip.days<2){trip.days++;}
function price(model,fees){
 const daily=fees[0];
 let total=model.days*daily;
 model.subtotal=total;
 return model.subtotal;
}
document.addEventListener('DOMContentLoaded', () => {
 document.querySelector('#loading').remove();
 const city=document.createElement('p');
 city.id='origin';
 city.className='mode';
 const title=document.createTextNode(trip.route.stops[0].from+' to '+trip.route.stops[0].to);
 city.appendChild(title);
 document.getElementById('route').appendChild(city);
 const via=document.createElement('p');
 via.className='stop';
 via.id='via';
 via.textContent=rates[1];
 document.querySelector('#route').appendChild(via);
 document.querySelector('#note').textContent='Budget: $'+price(trip,rates);
 document.querySelector('#note').prepend('Plan a trip. ');
 document.querySelector('#note').append(' for two days.');
});
function extend(){
 trip.days+=rates[2].step;
 if(trip.days>=4){
    document.getElementById('days').replaceChildren('Long stay: '+trip.days);
    const badge=document.createTextNode(rates[1]+' / Day '+trip.days);
    document.querySelector('#via').replaceChildren('');
    document.querySelector('#via').appendChild(badge);
    document.getElementById('days').setAttribute('class',trip.mode);
 }else{
    document.getElementById('days').innerText='Days: '+trip.days;
 }
}
document.getElementById('more').addEventListener('click',extend);
document.querySelector('#more').addEventListener("click", () => {
 document.getElementById('note').textContent=trip.title+price(trip,rates);
 document.querySelector('#note').textContent+=' at $'+rates[0]+' per day.';
});
document.getElementById('where').addEventListener('input', function(event){
 document.querySelector('#note').textContent='Planning: '+event.target.value;
});
"""
def site():
    return {b'/trip/start':(b'text/html',PAGE),
            b'/atlas.css':(b'text/css',STYLE[7:-8]),
            b'/trip/state.js':(b'text/javascript',SCRIPT),
            b'/find?q=river+walk':(b'text/html',b'<body><h1>River walk results</h1><a href="/trip/notes">Field notes</a></body>'),
            b'/trip/notes':(b'text/html',b'<body><h1>Notes from the estuary</h1><a href="https://atlas.test/about">About</a></body>'),
            b'/about':(b'text/html',b'<body><h1>About Delta Atlas</h1><a href="https://other.test/path">Outside</a></body>')}
def run(out):
    out.mkdir()
    with origin(site()) as (port,requests):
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
                print('Start',type_in(b,'atlas.test/trip/start'))
                painted(b'Plan a trip. Budget: $70 for two days.')
                painted(b'Kolkata to Belur')
                painted(b'River ferry')
                assert b'Kolkata to Belur' not in PAGE+SCRIPT and b'River ferry' not in PAGE
                print('PASS nested route, mixed fares and two new element nodes including a text child')
                assert b'Loading rates' not in commands()
                print('PASS remove, prepend, append and reference arguments on load')
                print('PASS DOMContentLoaded updated initial layout')
                b.capture('planner')
                assert paths()==[b'/trip/start',b'/atlas.css',b'/trip/state.js']
                assert b'Enter a destination' in commands()
                print('Add',click(b'Add a day'))
                b.capture('added')
                painted(b'Days: 3')
                assert b'2 days' not in commands()
                click(b'Add a day')
                painted(b'Long stay: 4')
                painted(b'River ferry / Day 4')
                print('PASS new text node from a click handler')
                painted(b'Estimated cost: $140 at $35 per day.')
                raw=commands()
                assert any(raw[i+40:].startswith(b'Long stay: 4') and struct.unpack_from('<I',raw,i+20)[0]==0x126455 for i in range(0,len(raw),128))
                print('PASS object and array state, computed price, text append, replaceChildren and class repaint')
                print('PASS local bindings, new subtotal property, innerText and class attribute')
                print('PASS registered click listeners, named function, conditional and second listener')
                b.capture('budget')
                click(b'Enter a destination')
                for key in 'river walx':b.key('spc' if key==' ' else key)
                b.key('backspace');b.key('k')
                b.capture('entry')
                painted(b'river walk|')
                painted(b'Planning: river walk')
                print('PASS registered input listener with corrected text')
                print('Preview',click(b'Preview'))
                b.capture('preview')
                painted(b'Next stop: river walk')
                assert len(requests)==3
                print('PASS script-backed click, keyboard entry, backspace and DOM update with no fetch')
                print('Search',click(b'Search'))
                b.capture('results')
                assert address()==b'https://atlas.test/find?q=river+walk' and b'River walk results' in commands()
                assert paths()[3:]==[b'/find?q=river+walk']
                print('PASS form GET, encoded space, URL and result')
                click(b'Field notes')
                assert b'Notes from the estuary' in commands()
                click(b'About')
                assert b'About Delta Atlas' in commands()
                assert click(b'Outside')[3]==1 and paths()[4:]==[b'/trip/notes',b'/about']
                print('PASS root and same-origin absolute links, off-origin refused')
                assert b.web()[10:12]==(3,0)
                assert b.click(18,48)[10:12]==(2,1) and b'Notes from the estuary' in commands()
                assert b.key('left')[10:12]==(1,2) and b'River walk results' in commands()
                assert b.click(42,48)[10:12]==(2,1) and b'Notes from the estuary' in commands()
                assert b.key('right')[10:12]==(3,0) and b'About Delta Atlas' in commands()
                assert b.key('r')[10:12]==(3,0) and b'About Delta Atlas' in commands()
                assert paths()[6:]==[b'/trip/notes',b'/find?q=river+walk',b'/trip/notes',b'/about',b'/about']
                print('PASS three history steps, toolbar and keyboard navigation, GET replay and reload without duplication')
                for k in range(2,-1,-1):assert b.key('left')[10:12]==(k,3-k)
                print('Back',b.web())
                assert b'Along the Hooghly' in commands()
                bottom=b.key('end')[6]
                assert bottom>0
                print('PASS scrolled to footer below the new nodes',bottom)
                click(b'Read field notes')
                assert paths()[-1]==b'/trip/notes' and b'Notes from the estuary' in commands()
                assert b.web()[10:12]==(1,0)
                last=len(paths())
                assert b.key('right')[10:12]==(1,0) and len(paths())==last
                print('PASS new branch discarded forward history')
                returned=b.key('left')
                print('Revisit after branch',returned,'requests',len(requests))
                assert returned[3]==10 and returned[6]==bottom,returned
                assert b.key('home')[6]==0
                painted(b'2 days')
                assert b'2 days' in commands() and b'Enter a destination' in commands()
                click(b'Enter a destination')
                for key in 'river walk':b.key('spc' if key==' ' else key)
                b.key('ret')
                assert paths()[-1]==b'/find?q=river+walk' and b'River walk results' in commands()
                print('PASS fresh navigation resets field and bindings, keyboard submit')
                print('PASS back to typed location, relative directory link')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS interactive guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
