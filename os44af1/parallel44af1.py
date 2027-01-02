"""Verify independent upload cursors, long Cookie headers and staggered replies."""
from pair44af1 import *
from extent44af1 import NET_COUNT
from layout44af1 import SCAN,BUSY
import hashlib,random
BLOCK=random.Random(447).randbytes(4096).hex().encode()
FIRST_VALUE=b'a'*238
SECOND_VALUE=b'b'*238
COOKIE=b'Cookie: line='+FIRST_VALUE+b'; zone='+SECOND_VALUE
SOURCE=b'''<body><p id="l">Waiting</p><p id="r">Pending</p><script>
 document.cookie="line=FIRST; Path=/; Secure";
 document.cookie="zone=SECOND; Path=/; Secure";
let block="CONTENT";
 fetch("/left",{method:"POST",body:new Blob(["L",block,block,block,block,block,block,block,block,block,block,block,block,block,"end"])}).then(r=>r.text()).then(t=>{document.getElementById("l").textContent=t;});
 fetch("/right",{method:"POST",body:new Blob([block,"R",block,block,block,block,block,block,block,block,block,block,block,block,block])}).then(r=>r.text()).then(t=>{document.getElementById("r").textContent=t;});
block="changed";
</script></body>'''.replace(b'CONTENT',BLOCK).replace(b'FIRST',FIRST_VALUE).replace(b'SECOND',SECOND_VALUE)

def run():
    gates={key:threading.Event() for key in (b'/left',b'/right')}
    expected={b'/left':b'L'+BLOCK*13+b'end',b'/right':BLOCK+b'R'+BLOCK*13}
    def reply(path):
        def send(peer):
            if not gates[path].wait(320):raise TimeoutError(path)
            body=b'Accepted '+path[1:]
            peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body)
        return send
    site={b'/':(b'text/html',SOURCE),**{k:reply(k) for k in gates}}
    print('Disposable signed build for a private direct TLS origin')
    with twin(site) as (_,requests):
        signed=sign44af1.verify(sign44af1.issue())
        with patch.object(sign44af1,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg))
                x.key('f1');x.key('f2');x.key('esc')
                print('Home',type_in(b,'atlas.test'))
                def view():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                try:
                    for i in range(320):
                        if len(requests)==3:break
                        if i%12==0:print('Received',[r.split()[1] for _,_,r in requests],x.u(NET_COUNT))
                        if i>5 and not x.u(HEAP_PHYS+PENDING-METADATA):raise AssertionError('early drain')
                        time.sleep(1)
                    else:raise TimeoutError('both bodies')
                    assert x.u(NET_COUNT)==192 and x.u(previous.PHYSICAL+SCAN+BUSY)==3
                    for _,_,request in requests[1:]:
                        head,body=request.split(b'\r\n\r\n',1)
                        path=head.split()[1]
                        assert head.startswith(b'POST ') and COOKIE in head.split(b'\r\n') and len(head)>416
                        assert b'Content-Length: %d'%len(body) in head.split(b'\r\n')
                        assert body==expected.pop(path)
                        print('PASS exact upload',path,len(head),len(body),hashlib.sha256(body).hexdigest())
                    assert not expected
                    for key in (b'/right',b'/left'):
                        gates[key].set()
                        for _ in range(60):
                            data=view()
                            if b'Accepted '+key[1:] in data:break
                            time.sleep(.5)
                        else:raise TimeoutError(key)
                        if key==b'/right':assert b'Accepted left' not in data
                    assert b'Accepted right' in data and not x.u(NET_COUNT)
                    print('PASS two POSTs held, right painted first, both results and all pages released')
                finally:
                    for gate in gates.values():gate.set()
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS parallel uploads, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
