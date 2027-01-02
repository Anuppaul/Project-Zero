"""Seed old-format lab records before boot and compare the upgraded work disk."""
from pair44af1 import *
from extent44af1 import STORE_LBA
import hashlib
def old(gen,value):
    b=bytearray(65536)
    struct.pack_into('<8sQ16xI',b,0,b'PZSTORE2',gen,76+len(value))
    struct.pack_into('<II64s4s',b,36,76+len(value),4,b'atlas.test',b'stop')
    b[112:112+len(value)]=value
    struct.pack_into('<BxHB3x64sQ72x60s300s',b,0xe020,5,4,26,b'atlas.test',1167696000,b'club',b'West')
    b[-32:]=hashlib.sha256(b[:-32]).digest()
    return bytes(b)
def run():
    site={b'/':(b'text/html',b'''<body><p id="name">Waiting</p><script>
let name=localStorage.getItem("stop");
localStorage.setItem("trip",name);
document.getElementById("name").textContent=name;
</script></body>''')}
    with twin(site) as (_,requests):
        signed=sign44af1.verify(sign44af1.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44af1,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            before=15424*512
            raw=bytearray(m.raw)
            assert not any(raw[before:before+131072])
            raw[before:before+131072]=old(11,b'Howrah')+old(12,b'Belur')
            m.raw=bytes(raw)
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg))
                x.key('f1');x.key('f2');x.key('esc')
                print('Home',type_in(b,'atlas.test'))
                assert b'Belur' in x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                close(x)
                dest=STORE_LBA*512
                expected=bytearray(98304)
                struct.pack_into('<8sQ16xI',expected,0,b'PZSTORE3',1,162)
                for i,k in enumerate([b'stop',b'trip']):
                    struct.pack_into('<II64s4s5s',expected,36+81*i,81,4,b'atlas.test',k,b'Belur')
                assert b'Cookie: club=West' in requests[0][2].split(b'\r\n')
                expected[0x16020:0x16220]=old(12,b'Belur')[0xe020:0xe220]
                expected[-32:]=hashlib.sha256(expected[:-32]).digest()
                oracle.raw[dest:dest+98304]=expected
                catalog(x,oracle);m.raw=x.g.disk.read_bytes()
                assert m.raw[before:before+131072]==raw[before:before+131072]
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS R44-T cookie and newest local record imported, both original banks intact and new packed disk exact')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
