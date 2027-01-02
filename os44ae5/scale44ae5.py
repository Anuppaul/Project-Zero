"""Hold sixteen independent TLS replies until the guest owns all sixteen windows."""
from pair44ae5 import *
from layout44ae5 import BUSY,SCAN,LANES
from extent44ae5 import NET_PT,NET_COUNT
def run(out,queued=False):
    total=LANES+int(queued)
    out.mkdir()
    gates=[threading.Event() for _ in range(total)]
    def reply(i):
        def send(peer):
            if not gates[i].wait(360):raise TimeoutError(i)
            peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 7\r\nConnection: close\r\n\r\nLine %02d'%i)
        return send
    page=b'<body><h1>Departure board</h1>'+b''.join(b'<p id="v%d">Waiting</p>'%i for i in range(total))
    page+=b'<script>'+b''.join(b'fetch("/%d").then(r=>r.text()).then(t=>{document.getElementById("v%d").textContent=t;});'%(i,i) for i in range(total))+b'</script></body>'
    site={b'/':(b'text/html',page),**{b'/%d'%i:reply(i) for i in range(total)}}
    print('Disposable signed build for a private direct TLS origin')
    with twin(site) as (port,requests):
        signed=sign44ae5.verify(sign44ae5.issue())
        with patch.object(sign44ae5,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                def paths():return [r.split()[1] for _,_,r in requests]
                def observe(n,arrivals=None):
                    if arrivals is None:arrivals=len(site)
                    for i in range(300):
                        state=(x.u(NET_COUNT),x.u(previous.PHYSICAL+SCAN+BUSY),x.u(HEAP_PHYS+PENDING-METADATA))
                        if i%15==0:print('Waiting',paths(),state)
                        if state[:2]==(n*96,(1<<n)-1) and len(requests)==arrivals and (n or not state[2]):break
                        time.sleep(1)
                    else:raise TimeoutError(state)
                    data=x.g.memory(x.p+NET_PT,12288)
                    ptes=[int.from_bytes(data[k:k+8],'little') for k in range(0,12288,8)]
                    assert not any(ptes[n*96:]) and all(v>>63 and v&7==7 for v in ptes[:n*96])
                    assert len({v>>12 for v in ptes[:n*96]})==n*96
                    print('PASS held',n,'unique RW NX pages',n*96)
                print('Page',type_in(b,'atlas.test'))
                try:
                    observe(LANES,1+LANES)
                    assert set(paths())=={b'/'}|{b'/%d'%i for i in range(LANES)}
                    gates[LANES-1].set()
                    if queued:
                        observe(LANES)
                        assert paths()[-1]==b'/16' and b'Line 15' in x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                        print('PASS seventeenth request admitted after the sixteenth response while fifteen remained held')
                        gates[-1].set()
                    observe(LANES-1)
                    assert set(paths())==set(site)
                finally:
                    for gate in gates:gate.set()
                observe(0)
                time.sleep(1)
                raw=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                assert all(b'Line %02d'%i in raw for i in range(total))
                print('PASS sixteen simultaneous HTTPS replies and all DOM results')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS scaled guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]),sys.argv[2:]==['--queue'])
