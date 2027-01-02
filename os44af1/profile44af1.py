"""Wire, rendered commands and disk witnesses across a real guest reboot."""
from pair44af1 import *
from extent44af1 import STORE_LBA,EXTRA
import hashlib
STYLE=PAGE[:PAGE.index(b'<section>')]
HOME=STYLE+b'''<section><h1>Book a ferry</h1><p id="route">Checking</p></section>
<article><p id="clock">Waiting</p><p id="state">Waiting</p></article>
<script>
document.cookie="club=West; Path=/; Secure; Expires=Thu, 01 Jan 2037 00:00:00 GMT";
POPULATE
localStorage.setItem("stop","Howrah");
localStorage.setItem("stop","Belur");
sessionStorage.setItem("line","Express");
document.cookie="view=Blue; Path=/; Secure";
document.cookie="ticket=wrong; Path=/";
let visible=document.cookie;
document.getElementById("state").textContent=visible;
let stop=localStorage.getItem("stop");
let upper=stop.toUpperCase();
document.getElementById("route").textContent=upper;
let data={fare:24};
fetch("/book",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)}).then(r=>r.text()).then(t=>{document.getElementById("clock").textContent=t;});
</script></body>'''
CHECK=STYLE+b'''<section><h1>Saved destination</h1><p id="stop">Missing</p></section>
<article><p id="clock">Waiting</p><p id="state">Waiting</p></article><script>
let total=localStorage.length;let where=localStorage.getItem("stop");
let count=sessionStorage.length;
let visible=document.cookie;
document.getElementById("stop").textContent=where+"    /    Records "+total;
document.getElementById("clock").textContent="Session items "+count;
document.getElementById("state").textContent="View "+visible;
</script></body>'''
ROWS=[(b'key%d'%i,b'value%d'%i) for i in range(16)]+[(b'notes',b'B'*65539)]
HOME=HOME.replace(b'POPULATE',b''.join(b'localStorage.setItem("%s","%s");'%(k,v) for k,v in ROWS))
def bank(gen,value):
    buf=bytearray(98304)
    struct.pack_into('<8sQ',buf,0,b'PZSTORE3',gen)
    pos=36
    for k,v in ROWS+[(b'stop',value)]:
        size=72+len(k)+len(v)
        struct.pack_into('<II64s',buf,pos,size,len(k),b'atlas.test')
        buf[pos+72:pos+size]=k+v
        pos+=size
    struct.pack_into('<I',buf,32,pos-36)
    for n,(k,v,flags) in enumerate([(b'ticket',b'R7',27),(b'club',b'West',26)]):
        pos=0x16000+32+n*512
        struct.pack_into('<BxHB3x64sQ72x60s300s',buf,pos,len(k)+1,len(v),flags,b'atlas.test',1167696000,k,v)
    buf[-32:]=hashlib.sha256(buf[:-32]).digest()
    return buf
def run(out):
    out.mkdir()
    def home(peer):
        peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nSet-Cookie: ticket=R7; Path=/; Secure; HttpOnly; Expires=Thu, 01 Jan 2037 00:00:00 GMT\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%len(HOME)+HOME)
    site={b'/':home,b'/book':(b'text/plain',b'Booking received'),b'/saved':(b'text/html',CHECK)}
    site[b'/form']=(b'text/html',b'<body><form method="POST" action="/order"><input name="q" placeholder="Station"><button>Reserve</button></form></body>')
    site[b'/order']=(b'text/html',b'<body><p>Form accepted</p></body>')
    print('Disposable signed build for a private direct TLS origin')
    with twin(site) as (_,requests):
        signed=sign44af1.verify(sign44af1.issue())
        with patch.object(sign44af1,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            start=STORE_LBA*512
            assert not any(oracle.raw[start:start+196608])
            def visit(path):
                print('Page',path,type_in(b,'atlas.test'+path))
            def top():
                x.key('f1');x.key('f2');x.key('esc')
            def raw():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
            def check(label):
                for i in range(75):
                    data=raw()
                    if label in data:return
                    if not i%10:print('Waiting',label,b.web(),[r.split()[:2] for _,_,r in requests], [data[k+40:k+62].split(bytes(1))[0] for k in range(0,min(1536,len(data)),128)],x.g.memory(x.p+EXTRA,48))
                    time.sleep(1)
                raise TimeoutError(label)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                top();visit('')
                check(b'Booking received');check(b'BELUR');check(b'view=Blue')
                assert b'ticket' not in raw() and len(requests)==2
                header,body=requests[1][2].split(b'\r\n\r\n')
                assert header.startswith(b'POST /book HTTP/1.1\r\n')
                assert b'Cookie: ticket=R7; club=West; view=Blue' in header.split(b'\r\n')
                assert b'Content-Length: 11' in header.split(b'\r\n') and b'Content-Type: application/json' in header
                assert body==b'{"fare":24}'
                print('PASS POST exact JSON, HttpOnly hidden and protected, three case-sensitive cookies')
                b.capture('booking')
                visit('/saved');check(b'Session items 1');check(b'Belur');check(b'View club=West');check(b'Records 18')
                print('PASS same-window storage and cookies across navigation')
                visit('/form')
                def click(label):
                    data=raw()
                    i=next(k for k in range(0,len(data),128) if data[k+40:].startswith(label))
                    left,top=struct.unpack_from('<II',data,i+4)
                    b.click(left+9,top+74)
                click(b'Station')
                for key in ['a','slash','b','spc','c','esc']:b.key(key)
                click(b'Reserve')
                check(b'Form accepted')
                header,body=requests[-1][2].split(b'\r\n\r\n')
                assert header.startswith(b'POST /order HTTP/1.1\r\n')
                assert b'Content-Type: application/x-www-form-urlencoded' in header
                assert body==b'q=a%2Fb+c' and b'Content-Length: 9' in header
                print('PASS QMP form POST, encoded body and clean request target')
                close(x)
                oracle.raw[start:start+196608]=bank(21,b'Belur')+bank(20,b'Howrah')
                disk=x.g.disk.read_bytes()
                if disk[start:start+196608]!=oracle.raw[start:start+196608]:
                    delta=[k for k in range(196608) if disk[start+k]!=oracle.raw[start+k]]
                    raise AssertionError((delta[:20],len(delta),disk[start:start+36]))
                catalog(x,oracle);m.raw=disk
                print('PASS two exact SHA256 storage generations',hashlib.sha256(disk[start:start+196608]).hexdigest())
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            for corrupt in [False,True]:
                if corrupt:
                    oracle.raw[start+244]^=1
                    m.raw=bytes(oracle.raw)
                with v.reboot(m) as x:
                    catalog(x,oracle)
                    b=Session(x,launch(x,pkg,True),out)
                    top();visit('/saved')
                    check(b'Session items 0');check(b'Howrah' if corrupt else b'Belur')
                    assert b'view=Blue' not in raw() and b'Cookie: ticket=R7; club=West' in requests[-1][2].split(b'\r\n')
                    check(b'View club=West');check(b'Records 18')
                    assert b'ticket' not in raw()
                    b.capture('recovered' if corrupt else 'persisted')
                    close(x);catalog(x,oracle)
                o.check()
                assert lab.m.nv(m.state)==oracle.digest()
                print('PASS older valid bank after damage' if corrupt else 'PASS 18 localStorage keys and two persistent cookies survived, session rows cleared on reboot')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
