"""External read-only oracle. Decode observed records, never generate a successor."""
from lab42 import *
def anchor42(slot):return digest(slot[32:64]+digest(slot))
def bank(data,gen):
    pos=bank_offset(gen)
    return data[pos:pos+abi.BANK]
def observe(slot,l,gen,app):
    tag,g,ident,length=struct.unpack_from('<8sIII',slot)
    assert len(slot)==abi.BANK and (tag,g,ident)==(abi.TAG,gen,app)
    assert not any(slot[20:32]+slot[64:512]+slot[512+length:])
    file=slot[512:512+length]
    off=l['db_plan']-3072
    sig,ver,entry,tx,ro,page,n,short,stamp,directory,limit=struct.unpack_from('<8s10I',file,off)
    assert (sig,ver,entry,tx,page,limit)==(b'PZLINK42',g,ident,l['ro_start']-4096,l['display_init'],abi.END)
    assert 0<n<=8192 and directory+8*n==4096+tx+ro
    assert struct.unpack_from('<I',file,492)[0]+1024==length
    assert file[:2]==b'MZ' and file[128:136]==bytes.fromhex('5045000064860400')
    assert [struct.unpack_from('<I',file,428+40*k)[0] for k in range(4)]==[0x60000020,0x40000040,0xc0000040,0x42000040]
    assert struct.unpack_from('<Q',file,length-928)==(0x400000+l['report'],)
    assert struct.unpack_from('<III',file,length-512)==(l['report'],12,0xa060)
    def locate(rva):
        if g%2 and page<=rva<page+8192:return (rva-page+4096)%8192+page
        return rva
    norm=bytearray(file[1024:1024+tx])
    i=page-4096
    if g%2:norm[i:i+8192]=norm[i+4096:i+8192]+norm[i:i+4096]
    seen=set();moved=0
    for site,target in struct.iter_unpack('<II',file[directory-3072:directory-3072+n*8]):
        assert 4096<=site<=4096+tx-4 and target<=l['image_end']
        pos=locate(site)
        assert pos+4+struct.unpack_from('<i',file,pos-3072)[0]==locate(target),(site,target)
        changed=set(range(site,site+4))
        assert not seen & changed
        seen.update(changed)
        moved+=int(locate(target)-pos!=target-site)
        norm[site-4096:site-4092]=bytes(4)
    assert bool(moved)==bool(g%2)
    code=bytes.fromhex('31dbc3') if not g else (b'\xb8'+struct.pack('<I',app)+bytes.fromhex(
        'bb0001000039849d00050000740cffc381fb2001000072ed31dbc3'))
    for pos,value in [(short,code.ljust(48,b'\xcc')),(stamp,b'%04d'%g),(off+3072+8,struct.pack('<II',g,app))]:
        assert norm[pos-4096:pos-4096+len(value)]==value
        norm[pos-4096:pos-4096+len(value)]=bytes(len(value))
    print('DECODE gen',gen,'app',hex(app),'references',n,'noncanonical displacements',moved,'slot',t.sha(slot),'anchor',anchor42(slot).hex(),flush=True)
    return file[:1024]+norm+file[1024+tx:],file
def successor(parent,child,l,app,srv):
    g,old=struct.unpack_from('<II',parent,8)
    assert child[32:64]==anchor42(parent)
    a,prev=observe(parent,l,g,old)
    b2,new=observe(child,l,g+1,app)
    assert a==b2 and prev!=new
    print('PASS guest image',g+1,'changed bytes',sum(x!=y for x,y in zip(prev,new)),
        'normalized',t.sha(net39.template(new,l,srv.config,srv.key)),flush=True)
def counters(g,drive):
    info={x.get('device'):x['stats'] for x in g.qmp('query-blockstats')}
    s=info.get(drive) or info['ide1-hd0' if drive=='work' else 'ide0-hd0']
    return tuple(s[k] for k in ('wr_bytes','wr_operations','flush_operations','failed_wr_operations'))
def private(x,client=False):
    x.stop()
    p,g=x.p,x.g
    workspace=set(range(p+abi.B,p+abi.LIMIT,4096))
    mapped=set()
    def walk(addr,depth,va,user):
        for j,e in enumerate(t.qwords(g,addr,512)):
            if not e:continue
            at=va+(j<<(12+9*(depth-1)))
            child=e&0xffffffffff000
            if user and depth==4 and j==0:
                assert e&7==3 and e&~32==b.q(g,p,0x123000)&~32
                continue
            assert (e&133)==(5 if user else 1)
            if depth>1:
                if user:assert child not in workspace
                walk(child,depth-1,at,user)
            elif child in workspace:
                assert not user and at==child and child not in mapped and e&2 and e>>63
                mapped.add(child)
            else:assert not e&2 or e>>63
    walk(p+0x123000,4,0,False)
    assert mapped==workspace
    for i in range(2+int(client)):
        walk(p+0x375000+0x7000*i if i<2 else b.row(g,p,i)[13],4,0,True)
    print('PASS private RW/NX pages',len(workspace),'user roots',2+int(client),'no W+X')
    x.start()
