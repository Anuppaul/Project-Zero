"""Real QMP interactions with the asynchronous application on a private TLS origin."""
from interactive44ae5 import *
import threading
from extent44ae5 import HEAP_PHYS,abi
from layout44ae5 import TASKS,METADATA,FIRST,ACTIVE,PENDING,SERIAL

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
<section><h1>Belur to Kolkata</h1><p id="route">Waiting for the pier</p></section>
<article><p id="fare">Calculating fare</p><p id="clock">Checking timetable</p></article>
<article><button id="check">Check service</button><button id="other">Check origin</button></article>
<footer><p id="state">Connecting to the terminal</p></footer>
<script>
let n=0;let pulse=0;
let timer=setInterval(()=>{n++;if(n==2){clearInterval(timer);document.getElementById("clock").textContent="Departures: "+n;}},100);
const canceled=setTimeout(()=>{document.getElementById("fare").textContent="Wrong";},40);
clearTimeout(canceled);
Promise.resolve(8).then(x=>x*3).then(f=>{document.getElementById("fare").textContent="Fare: Rs "+f;});
fetch("board").then(r=>r.text()).then(t=>{document.getElementById("route").textContent=t;})
.catch(()=>{document.getElementById("route").textContent="Fetch failed";})
.finally(()=>{document.getElementById("state").textContent="Timetable updated";});
document.getElementById("check").addEventListener("click",()=>{
pulse=setInterval(()=>{n++;document.getElementById("clock").textContent="Polling "+n;},300);
fetch("/service").then(r=>{return r.text();}).then(t=>{clearInterval(pulse);document.getElementById("clock").textContent="Service confirmed";document.getElementById("state").textContent=t;});});
document.getElementById("other").addEventListener("click",()=>{
fetch("https://other.test/clock").catch(()=>{document.getElementById("state").textContent="Outside origin refused";});});
</script></body>"""
def run(out):
    out.mkdir()
    site={b'/trip/start':(b'text/html',PAGE),b'/trip/board':(b'text/plain',b'Pier 4   /   Next ferry at 09:45'),
          b'/service':(b'text/plain',b'On schedule   /   Boarding at Pier 4')}
    waiting=threading.Event()
    release=threading.Event()
    class Delayed(dict):
        def __getitem__(self,key):
            if key==b'/service':
                waiting.set()
                if not release.wait(20):raise TimeoutError('timer did not repaint')
            return super().__getitem__(key)
    with origin(Delayed(site)) as (port,requests):
        signed=sign44ae5.verify(sign44ae5.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44ae5,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                def commands():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                def paths():return [r.split()[1] for _,_,r in requests]
                def queue():return [x.u(HEAP_PHYS+k-METADATA) for k in (SERIAL,ACTIVE,PENDING,FIRST,FIRST+2048,FIRST+4096)]
                def click(label):
                    raw=commands()
                    i=next(i for i in range(0,len(raw),128) if raw[i+40:i+40+len(label)]==label)
                    left,top=struct.unpack_from('<II',raw,i+4)
                    b.click(left+9,top+74,False)
                def painted(label):
                    import time
                    for i in range(180):
                        raw=commands()
                        if label in raw and queue()[2]==0:return
                        if i%10==0:print('Wait',label,queue(),b.web(),[raw[k+40:k+90].split(bytes(1))[0] for k in range(0,len(raw),128) if raw[k+40]])
                        time.sleep(1)
                    raise TimeoutError(label)
                print('Initial',type_in(b,'atlas.test/trip/start'),queue())
                painted(b'Timetable updated')
                assert b'Fare: Rs 24' in commands() and b'Wrong' not in commands()
                assert b'Departures: 2' in commands() and b'Next ferry at 09:45' in commands()
                assert paths()==[b'/trip/start',b'/trip/board'],paths()
                print('PASS chained result, cancelled timeout, interval twice, relative fetch and finally')
                b.capture('timetable')
                click(b'Check service')
                assert waiting.wait(90),'missing GET'
                try:
                    def pulse():
                        raw=commands()
                        if b'Polling ' not in raw:return 0
                        return int(raw.split(b'Polling ')[1].split(bytes(1))[0])
                    before=pulse()
                    x.wait(lambda:pulse()>before, 'timer repaint while HTTP reply held', 15)
                    print('PASS timer repainted during held HTTP response',before,pulse())
                finally:release.set()
                painted(b'On schedule')
                assert paths()==[b'/trip/start',b'/trip/board',b'/service']
                b.capture('boarding')
                print('PASS click triggered same-origin GET and repaint')
                click(b'Check origin');painted(b'Outside origin refused')
                assert len(requests)==3 and all(b'Host: atlas.test' in r for _,_,r in requests)
                assert b.web()[10:12]==(0,0)
                print('PASS cross-origin rejection with no request and unchanged history')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS async guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
