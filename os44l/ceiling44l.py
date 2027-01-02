"""Exercise the final five executable bytes of a fully occupied dynamic slot."""
from interactive44l import origin,patch,sign44l,Session,lab,rig,machine,install,launch,catalog,close,type_in,previous
import application44l as app
from extent44l import SPLIT,LIMIT,ENTRY,unpack,struct

def high_entry(raw):
    # The regular interpreter entry remains at the start of the second
    # extent. Redirect its call gate through one rel32 edge on page 23.
    span=LIMIT-SPLIT
    old=bytes.fromhex('48b8')+struct.pack('<Q',ENTRY)+bytes.fromhex('ffe0')
    new=bytes.fromhex('48b8')+struct.pack('<Q',ENTRY+span-5)+bytes.fromhex('ffe0')
    assert raw.count(old)==1 and len(raw)<=LIMIT-5
    return raw.replace(old,new).ljust(LIMIT-5,b'\xcc')+b'\xe9'+struct.pack('<i',-span)

def run():
    page=b"""<body><div id="host"></div><script>
    const plan={items:['Ceiling',23,true,null]};
    const el=document.createElement('p');
    el.textContent=plan.items[0]+' '+plan.items[1];
    document.getElementById('host').appendChild(el);
    </script></body>"""
    assert b'Ceiling 23' not in page
    with origin({b'/':(b'text/html',page)}) as (port,requests):
        code=high_entry(app.program())
        with patch.object(app,'program',lambda:code):
            signed=sign44l.verify(sign44l.issue())
        print('Disposable signed boundary build on a private direct TLS origin')
        with patch.object(sign44l,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            assert unpack(pkg)==code
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg))
                x.key('f1');x.key('f2');x.key('esc')
                assert type_in(b,'atlas.test')[3]==10 and len(requests)==1
                raw=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                assert b'Ceiling 23' in raw
                print('PASS interpreter via the final five bytes of page 23, typed data and live text')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS maximum slot, release, medium and TPM')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
