"""Real keyboard events, independent full renders, private memory and VGA readback."""
from workloads import *
from reference import Model,Image
import hashlib
def screens(g,p,model,label,artifacts):
    g.qmp('screendump',filename='frame.ppm')
    expected=model.image().tobytes()
    with Image.open(g.base/'frame.ppm') as im:
        assert im.size==(640,480)
        actual=im.convert('RGB').tobytes()
        if artifacts and (label=='initial' or (label=='tab' and model.order[-1]==3) or (label=='f12' and model.order[-1]==2)):
            im.save(z.HERE/(label+'.png'))
    assert actual==expected,(label,next((i//3%640,i//1920,u,v) for i,(u,v) in enumerate(zip(actual,expected)) if u!=v))
    buf=g.memory(p+BACK,1228800)
    assert buf[0::4]==expected[2::3] and buf[1::4]==expected[1::3] and buf[2::4]==expected[0::3] and not any(buf[3::4])
    return hashlib.sha256(actual).hexdigest()
def service_maps(g,p,fault):
    root=p+0x375000
    nx=1<<63
    for k in (0,1):
        addr=root+0x7000*k
        # Exact user tree. Supervisor root at index zero is shared, U/S clear.
        expected={0:b.q(g,p,0x123000)&~32,8:addr+4096+7,4096:addr+8192+7,8192:addr+12288+7,
                  12288:addr+24576+5,12296:addr+16384+nx+7,12312:addr+20480+nx+7}
        if not k:
            expected[12320]=p+0x41a000+nx+5
            for n in range(300):expected[12416+8*n]=p+0x1b0000+4096*n+nx+7
        actual={i*8:e&~(96 if i>=1536 else 32) for i,e in enumerate(t.qwords(g,addr,2048)) if e}
        assert expected==actual,(list(actual.items()-expected.items())[:4],list(expected.items()-actual.items())[:4])
    worker=z.render.worker(f.k.Bytes,fault)
    assert g.memory(root+0x6100,len(worker))==worker
    assert g.memory(p+STATE+120,8)==b'PZSCN035'
def livepage(g,p,i):
    addr=m.arena(g,p)[i*32+4]&0xfffff000
    return g.memory(addr,128) if addr else bytes(128)
def ready(g,p,bounds,condition):
    deadline=time.monotonic()+45
    while True:
        time.sleep(.06)
        if condition():
            v.pause_poll(g,p,bounds)
            if condition():return
            g.qmp('cont')
        if time.monotonic()>deadline:
            print('timeout',t.qwords(g,p+STATE,16),t.qwords(g,p+LIVE,7),[b.row(g,p,k)[:10] for k in range(5)])
            raise RuntimeError('frame timeout')
def check(g,p,bounds,mod,ps,n,fault,artifacts,ending):
    model=Model()
    def idle():
        return not b.q(g,p,STATE) and not b.q(g,p,LIVE+24) and not b.q(g,p,STATE+80)
    def initial():
        return b.q(g,p,0x380048)==1 and all(m.hb(g,p,i)>=6 for i in (2,3,4)) and idle()
    ready(g,p,bounds,initial)
    service_maps(g,p,fault)
    for i in range(2,5):
        t.live(g,p,i,ps[NAMES[i-2]])
        assert livepage(g,p,i)[120]==1
    assert b.q(g,p,STATE+56)>=14 and b.q(g,p,STATE+40)==0
    assert b.q(g,p,STATE+72)==0 and b.q(g,p,STATE+64)==0
    assert b.q(g,p,LIVE)==2+(2<<32) and g.memory(p+LIVE+32,2)==bytes([3,2])
    assert livepage(g,p,3)[104:112]!=bytes(8)
    roots=[b.row(g,p,i)[13] for i in (2,3,4)]
    print('PASS pinned service mappings, signed v6 app roots, stale/foreign tokens, no-grant app and invalid submissions')
    print('frame initial',screens(g,p,model,'initial',artifacts))
    workload=['a','tab','b','right','down','equal','left','up','minus','c','e','f12','right','tab','a','f12',ending,'esc']
    live={2,3,4}
    for k in workload:
        seen=b.q(g,p,0x199000+168)
        before=t.qwords(g,p+STATE,12)
        old={i:m.hb(g,p,i) for i in live}
        target=model.order[-1]
        model.step(k)
        if k in ('x','d'):live.remove(target)
        def event(down):
            g.qmp('input-send-event',events=[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':k}}}])
        start=time.monotonic()
        g.qmp('cont');event(True);time.sleep(.045);event(False)
        def done():
            return b.q(g,p,0x199000+168)>=seen+2 and b.q(g,p,STATE+8)>before[1] and idle() and all(m.hb(g,p,i)>old[i] for i in live)
        ready(g,p,bounds,done)
        ms=(time.monotonic()-start)*1000
        cur=t.qwords(g,p+STATE,12)
        left,top,right,bottom=struct.unpack('<4I',g.memory(p+STATE+96,16))
        area=(right-left)*(bottom-top)
        assert cur[1]==before[1]+1 and cur[2]-before[2]==area
        assert 0<=left<right<=640 and 0<=top<bottom<=480
        assert cur[8]-before[8]==int(k not in ('tab','f12')) and cur[9]==0
        assert cur[4]-before[4]==int(k=='f12') and cur[5]-before[5]==int(fault and k=='f12')
        assert b.q(g,p,LIVE)==(len(model.order)<<32)+(model.order[-1] if model.order else 0)
        assert g.memory(p+LIVE+32,14)==bytes(model.order).ljust(14,bytes(1))
        if k=='f12':
            assert area==307200 and cur[6]==(6 if fault else 0)
            service_maps(g,p,fault)
        else:assert area<307200
        if k=='a':assert area==176*14
        if k=='b':assert area==24*111
        if k in ('x','d'):
            assert not any(m.arena(g,p)[target*32:target*32+31]) and b.cap(g,p,target)[4]==0
            assert b.row(g,p,target)[6:8]==((1,6) if k=='x' else (0,0))
        for i in live:
            assert b.row(g,p,i)[13]==roots[i-2] and b.row(g,p,i)[0]==1
            if i in model.count:assert struct.unpack_from('<Q',livepage(g,p,i),88)[0]==model.count[i]
        for i in [2,3]:
            if i not in model.order:assert not any(g.memory(p+LIVE+256*i,256))
        digest=screens(g,p,model,k,artifacts)
        print('frame',k,'focus',model.order[-1] if model.order else 0,'pixels',area,'ms',round(ms,1),digest,flush=True)
    assert b.q(g,p,STATE+32)==2 and b.q(g,p,STATE+40)==2*int(fault)
    assert b.q(g,p,STATE+64)==14
    print('PASS 19 exact frames, 14 targeted key deliveries, 2 restarts, service faults',cur[5],'client ending',ending)
def run(n=4,fault=False,artifacts=False,ending='x'):
    mod,ps=packages()
    with tempfile.TemporaryDirectory() as state,profile():
        assert m.nv(state,mod)==m.genesis(mod)
        disk=t.run(n,mod,ps,medium('catalog35',ps),'catalog35',{},state)
        raw=medium('desktop35',ps,disk)
        efi,labels=z.image(mod,'desktop35',fault)
        v.c.EFI=efi;v.c.IMG=f.k.disk(efi);v.c.READY=v.READY
        print('desktop35',n,'fault',fault,len(efi),t.sha(efi),flush=True)
        with m.attach(state),t.guest(n),contextlib.closing(v.Guest(256,False,initial=raw)) as g:
            magic,p,_,entry=struct.unpack('<8sQQQ',g.wait());assert magic==b'PZLIVE02'
            with patch.object(b,'SIZE',END):er,size,hs,sections=b.pe()
            base=entry-er
            assert p==base+sections['.data'][1]
            check(g,p,v.c.poll_bounds(base,sections),mod,ps,n,fault,artifacts,ending)
            for name in ('.text','.rdata'):
                vs,va,rs,ro,_=sections[name]
                assert g.memory(base+va,min(vs,rs))==efi[ro:ro+min(vs,rs)]
            t.memory(g,p,n,base,sections,size)
            assert g.disk.read_bytes()==raw
            gen,cat=m.snapshot(raw)
            assert gen==4 and g.memory(p+0x388000,5120)==cat
        assert m.nv(state)==m.sha(cat[16:48]+m.sha(cat))
        print('PASS desktop35',n,'fault',fault,'unchanged disk and TPM',t.sha(raw))
if __name__=='__main__':run(int(sys.argv[1]),'--fault' in sys.argv,'--artifacts' in sys.argv,'d' if '--exit' in sys.argv else 'x')
