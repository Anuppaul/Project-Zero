"""A private origin sends more than the browser's retained prefix over TLS 1.3."""
from fixture44g import origin,patch
from session44g import *
from web44g import WIRE_BYTES,BODY_BYTES,PARTIAL_VIEW,RECEIVED,BUDGET,previous,SCAN
import sign44g,sys

def run(out):
    out.mkdir()
    body=b'<!doctype html><html><head><title>Stream check</title></head><body><p>Authenticated response</p>'+b' '*2097152+b'<p>Final record</p></body></html>'
    with origin(body) as (port,requests):
        fixture=sign44g.verify(sign44g.issue())
        print('Disposable private test CA, streamed source',len(body))
        with patch.object(sign44g,'release',lambda:fixture),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                b.key('l')
                for key in 'atlas.test':b.key('dot' if key=='.' else key)
                before=b.fields(0x218,'I')[0]
                b.key('ret',False)
                def u(k):return x.u(previous.PHYSICAL+SCAN+k)
                for i in range(320):
                    time.sleep(1)
                    if b.fields(0x218,'I')[0]>before:break
                    if i%30==0:print('Bytes consumed',u(0x1120))
                b.capture('stream')
                print('HTTP, body, retained, prefix-only',u(WIRE_BYTES),u(BODY_BYTES),u(RECEIVED),u(PARTIAL_VIEW))
                assert b.web()[3]==10 and u(BODY_BYTES)==len(body) and u(WIRE_BYTES)>len(body)
                assert u(RECEIVED)==BUDGET and u(PARTIAL_VIEW)==1 and len(requests)==1
                assert b'Stream check' in x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                print('PASS streamed delivery including final record, bounded prefix only in reader')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS streaming, catalog, media and TPM')
if __name__=='__main__':run(Path(sys.argv[1]))
