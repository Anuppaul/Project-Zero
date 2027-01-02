"""Exercise the final five executable bytes of a fully occupied dynamic slot."""
from interactive44m import origin,patch,sign44m,Session,lab,rig,machine,install,launch,catalog,close,type_in,previous
import application44m as app
from extent44m import HEAD,SPLIT,LIMIT,ENTRY,unpack,struct

def high_entry(raw):
    # The regular interpreter entry remains at the start of the second
    # extent. Redirect its call gate through one rel32 edge on page 41.
    span=LIMIT-SPLIT
    old=bytes.fromhex('48b8')+struct.pack('<Q',ENTRY)+bytes.fromhex('ffe0')
    new=bytes.fromhex('48b8')+struct.pack('<Q',ENTRY+span-5)+bytes.fromhex('ffe0')
    assert raw.count(old)==1 and len(raw)<=LIMIT-5
    import random
    return raw.replace(old,new)+random.Random(4413).randbytes(LIMIT-5-len(raw))+b'\xe9'+struct.pack('<i',-span)

def run():
    page=b"""<body><div id="host"></div><script>
    const plan={items:['Ceiling',41,true,null]};
    const root=document.getElementById('host');
    const old=document.createElement('div');
    root.appendChild(old);
    const el=document.createElement('p');
    el.textContent=plan.items[0]+' '+plan.items[1];
    root.insertBefore(el,old);
    const link=old.previousSibling;
    const owner=link.parentNode;
    owner.removeChild(old);
    function churn(n){let pair=[{seq:n,label:'payload'}];pair.push(pair);}
    let i=0;while(i<320){churn(i);i++;}
    const retained=owner.firstChild;
    retained.textContent+=' ready';
    </script></body>"""
    assert b'Ceiling 41' not in page
    with origin({b'/':(b'text/html',page)}) as (port,requests):
        code=high_entry(app.program())
        with patch.object(app,'program',lambda:code):
            signed=sign44m.verify(sign44m.issue())
        print('Disposable signed boundary build on a private direct TLS origin')
        with patch.object(sign44m,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            assert unpack(pkg)==code and len(pkg)-HEAD>65536
            print("Packed extension",len(pkg)-HEAD,"bytes")
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg))
                x.key('f1');x.key('f2');x.key('esc')
                assert type_in(b,'atlas.test')[3]==10 and len(requests)==1
                raw=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                assert b'Ceiling 41 ready' in raw
                from extent44m import HEAP_PHYS,POOL,RUNS,DOC,TREE_LINKS
                def read(at):return x.u(HEAP_PHYS+at-POOL)
                assert read(RUNS)>=19 and read(RUNS+4)>=600
                def links(handle):
                    assert 0<=handle-POOL<256*512 and (handle-POOL)%512==0
                    p=TREE_LINKS+((handle-POOL)>>4)
                    return [read(p+i*4) for i in range(6)]
                child=read(0+DOC)
                rows=set()
                def inspect(child,owner):
                    prev=0
                    while child:
                        assert child not in rows
                        rows.add(child)
                        parent,first,last,back,nxt,me=links(child)
                        assert (parent,back,me)==(owner,prev,child)
                        assert inspect(first,child)==last
                        prev,child=child,nxt
                    return prev
                inspect(child,0)
                assert len(rows)>=7
                print('PASS live document links',len(rows),'GC cycles',read(RUNS),'reclaimed',read(RUNS+4))
                print('PASS interpreter via the final five bytes of page 41, typed data and live text')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS maximum slot, release, medium and TPM')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
