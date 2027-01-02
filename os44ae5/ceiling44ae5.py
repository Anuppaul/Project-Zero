"""Exercise the final five executable bytes of a fully occupied dynamic slot."""
from interactive44ae5 import origin,patch,sign44ae5,Session,lab,rig,machine,install,launch,catalog,close,type_in,previous
import application44ae5 as app
from extent44ae5 import HEAD,SPLIT,LIMIT,ENTRY,unpack,struct

def high_entry(raw):
    # The regular interpreter entry remains at the start of the second
    # extent. Redirect its call gate through one rel32 edge on page 78.
    span=LIMIT-SPLIT
    old=bytes.fromhex('48b8')+struct.pack('<Q',ENTRY)+bytes.fromhex('ffe0')
    new=bytes.fromhex('48b8')+struct.pack('<Q',ENTRY+span-5)+bytes.fromhex('ffe0')
    assert raw.count(old)==1 and len(raw)<=LIMIT-5
    import random
    return raw.replace(old,new)+random.Random(4783).randbytes(LIMIT-5-len(raw))+b'\xe9'+struct.pack('<i',-span)

def run():
    page=b"""<body><div id="host"></div><script>
    const plan={items:['Ceiling',78,true,null]};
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
    const rows=document.querySelectorAll('i');
    const last=rows.item(1099);
    const pick=last.closest('div');
    const ok=last.matches('i');
    const sample=[1,4,9,16];
    sample.reverse();sample.unshift(25);
    const values=sample.slice(1,-1);
    const first=values.shift();
    retained.textContent+=' ready '+rows.length+' '+ok+' '+pick.childElementCount+' '+first+' '+values.at(-1);
    </script></body>"""
    page=page.replace(b'<body>',b'<body><div style="display:none">'+b'<i></i>'*1100+b'</div>')
    assert b'Ceiling 78' not in page
    small=b'''<body><UL ID=trip><LI class="one here">North<LI>South</UL><div id="out"></div><script>
    const a=document.querySelector('.here');
    const u=a.parentElement;
    const b=u.lastElementChild;
    const box=document.getElementById('out');
    const f=document.createDocumentFragment();
    const c=b.cloneNode(true);
    const z=u.querySelectorAll('li');
    const t=z.item(2);
    a.textContent=t;
    const missing=a.hasChildNodes();
    a.textContent='North';
    c.textContent=a.textContent+' '+b.textContent+' '+u.childElementCount+' '+missing;
    f.appendChild(c);
    box.appendChild(f);
    </script></body>'''
    trim=(b'<body><div id="top">'+b'<i></i>'*1100+b'''</div><script>
    let r=document.querySelector("#top");
    r.textContent="first";
    function gc(n){let a=[n];}
    let i=0;while(i<80){gc(i);i++;}
    r.textContent="Reclaimed";i=0;while(i<80){gc(i);i++;}
    </script></body>''')
    site={b'/trim':(b'text/html',trim),b'/':(b'text/html',page), b'/small':(b'text/html',small),
          b'/plain':(b'text/html',b'<body><p>Static view</p></body>')}
    with origin(site) as (port,requests):
        code=high_entry(app.program())
        with patch.object(app,'program',lambda:code):
            signed=sign44ae5.verify(sign44ae5.issue())
        print('Disposable signed boundary build on a private direct TLS origin')
        with patch.object(sign44ae5,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            assert unpack(pkg)==code and len(pkg)-HEAD>65536
            print("Packed extension",len(pkg)-HEAD,"bytes")
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg))
                x.key('f1');x.key('f2');x.key('esc')
                assert type_in(b,'atlas.test')[3]==10 and len(requests)==1
                raw=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                assert b'Ceiling 78 ready 1100 true 1100 16 4' in raw
                print('PASS static NodeList of 1100, matches, closest, shift, unshift, reverse, slice and at')
                from extent44ae5 import HEAP_PHYS,POOL,RUNS,DOC,TREE_LINKS,METADATA,PAGES_N,TABLE_N,CELLS,CAPACITY
                def read(at):return x.u(HEAP_PHYS+at-METADATA)
                assert read(RUNS)>=19 and read(RUNS+4)>=600
                def links(handle):
                    assert 0<=handle-POOL<CELLS*512 and (handle-POOL)%512==0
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
                assert len(rows)>=1108 and read(CAPACITY)==CELLS
                assert x.u(PAGES_N)==512
                leaves=struct.unpack('<512Q',x.g.memory(x.p+TABLE_N,4096))
                assert not any(leaves[63:65]) and not any(leaves[321:])
                undo=struct.unpack('<512Q',x.g.memory(x.p+TABLE_N+4096,4096))
                assert not any(undo[:65]+undo[321:336]+undo[496:])
                assert all((e&~0xfffff060)==(1<<63)|7 for e in leaves[65:321]+undo[65:321])
                assert len(set(e&0xfffff000 for e in leaves[1:63]+leaves[65:321]+undo[65:321]))==574
                print('PASS growth from empty to',read(CAPACITY),'slots with',x.u(PAGES_N),'fresh RW/NX pages including rollback')
                print('PASS live document links',len(rows),'GC cycles',read(RUNS),'reclaimed',read(RUNS+4))
                print('PASS interpreter via the final five bytes of page 78, typed data and live text')
                from extent44ae5 import TRIMS
                assert type_in(b,'atlas.test/trim')[3]==10
                assert read(TRIMS)>0 and read(RUNS+4)>=1100
                assert x.u(PAGES_N)==16 and read(CAPACITY)==64
                for base in [TABLE_N,TABLE_N+4096]:
                    assert not any(x.g.memory(x.p+base+73*8,248*8))
                assert b'Reclaimed' in x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                print('PASS in-document trim to 64 slots, releases',read(TRIMS),'collected',read(RUNS+4))
                assert type_in(b,'atlas.test/small')[3]==10
                raw=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                assert b'North South 2 false' in raw and read(CAPACITY)==64 and x.u(PAGES_N)==16
                print('PASS omitted LI ends, class selection, element traversal, clone, fragment, nullable textContent, 16 live and undo pages')
                assert type_in(b,'atlas.test/plain')[3]==10 and len(requests)==4
                assert not read(CAPACITY) and not x.u(PAGES_N)
                assert not any(x.g.memory(x.p+TABLE_N+65*8,256*8))
                assert not any(x.g.memory(x.p+TABLE_N+4096,336*8))
                print('PASS replacement shrank the heap from 512 pages to 16 then zero')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS maximum slot, release, medium and TPM')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
