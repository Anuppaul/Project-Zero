"""Seed old-format lab records before boot and compare the upgraded work disk."""
from pair44ae3 import *
from extent44ae3 import STORE_LBA
import hashlib
def old(gen,value):
    b=bytearray(8192)
    struct.pack_into('<8sQ',b,0,b'PZSTORE1',gen)
    struct.pack_into('<BxH4x144s60s300s',b,32,5,len(value),b'atlas.test',b'stop',value)
    b[-32:]=hashlib.sha256(b[:-32]).digest()
    return bytes(b)
def run():
    site={b'/':(b'text/html',b'''<body><p id="name">Waiting</p><script>
let name=localStorage.getItem("stop");
localStorage.setItem("trip",name);
document.getElementById("name").textContent=name;
</script></body>''')}
    with twin(site) as (_,requests):
        signed=sign44ae3.verify(sign44ae3.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44ae3,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            before=15360*512
            raw=bytearray(m.raw)
            assert not any(raw[before:before+16384])
            raw[before:before+16384]=old(11,b'Howrah')+old(12,b'Belur')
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
                expected[-32:]=hashlib.sha256(expected[:-32]).digest()
                oracle.raw[dest:dest+98304]=expected
                catalog(x,oracle);m.raw=x.g.disk.read_bytes()
                assert m.raw[before:before+16384]==raw[before:before+16384]
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS R44-S newest local record imported, both original banks intact and new packed disk exact')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
