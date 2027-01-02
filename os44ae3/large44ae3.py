"""Direct TLS 1.3 fixture at the native 1 MiB document limit."""
import layout44ae3
from fixture44h import origin,patch
from session44ae3 import *
from web44h import WIRE_BYTES,BODY_BYTES,PARTIAL_VIEW,RECEIVED,BUDGET,previous,SCAN
import sign44ae3,sys

def run(out):
    out.mkdir()
    # Fill exactly the native source capacity. Decoration and title text do
    # not consume paint records. The final heading follows all of that data.
    prefix=b'<html><head><style>body{padding:16px;background:white;color:#103860}p{margin-bottom:4px}</style></head><body><h1>Field journal</h1>'
    lines=b''.join(b'<p title="Record %04d '%i+b'tide levels '*89+b'">Station %04d</p>'%i for i in range(920))
    tail=b'<h2>Final record</h2></body></html>'
    body=(prefix+lines).ljust(1048576-len(tail))+tail
    assert len(body)==1048576
    with origin({b'/':(b'text/html',body)}) as (port,requests):
        fixture=sign44ae3.verify(sign44ae3.issue())
        print('Disposable private test CA, streamed source',len(body))
        with patch.object(sign44ae3,'release',lambda:fixture),machine({}) as (m,pkg,medium,o):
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
                assert b.web()[7]>800
                print('HTTP, body, retained, prefix-only',u(WIRE_BYTES),u(BODY_BYTES),u(RECEIVED),u(PARTIAL_VIEW))
                assert b.web()[3]==10 and u(BODY_BYTES)==len(body) and u(WIRE_BYTES)>len(body)
                assert u(RECEIVED)==u(WIRE_BYTES) and u(PARTIAL_VIEW)==0 and len(requests)==1
                assert b'Field journal' in x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                for i in range(0,len(body),32768):
                    assert x.g.memory(x.p+previous.PHYSICAL+previous.SOURCE+i,32768)==body[i:i+32768]
                view=b.key('end')
                assert view[6]==view[7]-11 and view[6]>800
                cmds=x.g.memory(x.p+previous.FROZEN,view[15]*128)
                assert b'Station 0919' in cmds and b'Final record' in cmds
                b.capture('stream')
                print('PASS streamed delivery, exact 1 MiB source, last station and final heading',view[6],view[7])
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS streaming, catalog, media and TPM')
if __name__=='__main__':run(Path(sys.argv[1]))
