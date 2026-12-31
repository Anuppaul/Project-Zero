"""R36 hardware-keyboard acceptance and independent VGA checks."""
from apps36 import *
from regress import service_maps,old
from records import SIDE,FROZEN
from PIL import Image
def check(g,p,bounds,mod,ps,n,fault,artifacts):
    def idle():
        return not b.q(g,p,STATE) and not b.q(g,p,LIVE+24) and not b.q(g,p,STATE+80)
    def initial():
        return b.q(g,p,0x380048)==1 and all(m.hb(g,p,i)>=6 for i in (2,3,4)) and idle()
    old.ready(g,p,bounds,initial)
    service_maps(g,p,fault)
    for i in range(2,5):
        t.live(g,p,i,ps[NAMES[i-2]])
        assert old.livepage(g,p,i)[120]==1
    print('ready',t.qwords(g,p+STATE,16))
    from oracle36 import Model
    model=Model()
    def page(i):
        addr=m.arena(g,p)[i*32+4]&0xfffff000
        return g.memory(addr,4096)
    roots={i:b.row(g,p,i)[13] for i in (2,3,4)}
    samples=[];frames=[]
    def snap(k,ms=0,save=False,moving=None):
        assert not b.q(g,p,STATE) and b.q(g,p,LIVE)&0xffffffff==model.order[-1]
        # A new meter may be queued immediately after a frame was presented.
        # The frozen copy belongs to the last completed frame whenever flight=0.
        live=bytearray(g.memory(p+SIDE,16384));front=g.memory(p+FROZEN,16384)
        if moving is not None:
            begin=moving*1024+512
            for off in (24,120):live[begin+off:begin+off+4]=front[begin+off:begin+off+4]
        else:assert idle()
        assert live==front
        for i in model.order:
            rec=front[i*1024:i*1024+1024]
            data=page(i)
            if i!=moving:assert data[0x500:0x900]==rec
            assert b.row(g,p,i)[13]==roots[i] and b.row(g,p,i)[0]==1
            assert struct.unpack_from('<Q',data,88)[0]==model.calls[i]
            src=model.text[i].encode()
            assert struct.unpack_from('<3I',rec,28)==(len(src),*model.position[i]),(k,i,rec[28:90])
            assert rec[40:40+len(src)]==src,(k,i,rec[40:90],src)
            assert [rec[j*128+24] for j in range(1,7)]==model.values[i],(k,i,model.values[i],rec[152::128])
        assert b.q(g,p,STATE+64)==sum(model.calls.values()) and b.q(g,p,STATE+72)==0
        digest=old.screens(g,p,model,k,False)
        if artifacts and save:
            with Image.open(g.base/'frame.ppm') as img:img.save(z.HERE/(k+'.png'))
        frames.append(digest)
        print('VGA',len(frames),k,'focus',model.order[-1],'ms',round(ms,2),digest,flush=True)
    snap('initial',save=True)
    assert b.q(g,p,STATE+56)>=30
    def next_sample(condition):
        # Stop first. Reading the live scene one field at a time while
        # running can skip every short gap between adjacent presentations.
        until=time.monotonic()+30
        while time.monotonic()<until:
            time.sleep(.019)
            v.pause_poll(g,p,bounds)
            if condition():return
            g.qmp('cont')
        raise RuntimeError('no complete animation sample')
    def key(k,s=None,c=None,a=None,value=None,save=None):
        i=model.order[-1]
        before=t.qwords(g,p+STATE,12)
        seen=b.q(g,p,0x199000+168)
        count=m.hb(g,p,i)
        if k=='tab':model.order.reverse()
        elif k!='f12':model.calls[i]+=1
        if s is not None:
            model.text[i]=s
            if c is None:c=len(s.encode())
            model.position[i]=[c,c if a is None else a]
        if value is not None:
            for ix,vv in value.items():model.values[i][ix]=vv
        def event(down):
            g.qmp('input-send-event',events=[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':k}}}])
        start=time.monotonic()
        g.qmp('cont');event(True);time.sleep(.045);event(False)
        def done():
            if b.q(g,p,0x199000+168)<seen+2 or not idle():return False
            if k=='f12':return b.q(g,p,STATE+32)>before[4]
            if k=='tab':return b.q(g,p,STATE+8)>before[1]
            return b.q(g,p,STATE+64)>before[8] and m.hb(g,p,i)>count+1
        def displayed():
            return struct.unpack('<I',g.memory(p+FROZEN+i*1024+512+120,4))[0]
        def newer(step):
            return not b.q(g,p,STATE) and displayed()>step
        if k=='f5':next_sample(lambda:newer(0) and b.q(g,p,0x199000+168)>=seen+2)
        else:old.ready(g,p,bounds,done)
        ms=(time.monotonic()-start)*1000
        if k=='f5':
            startval,target=model.values[i][3:5]
            delta=target-startval
            sequence=[]
            while True:
                data=page(i)
                active,epoch,step=struct.unpack_from('<I4xQI',data,128)
                assert 0<=step<=32 and active==int(step!=32)
                ticks=b.q(g,p,0x134108)-epoch
                assert ticks>=4*step
                assert data[0x718]==startval+int(delta*step*(64-step)/1024)
                submitted=step
                step=displayed()
                assert 0<step<=submitted
                model.values[i][3]=startval+int(delta*step*(64-step)/1024)
                if step and (not sequence or step!=sequence[-1]):
                    sequence.append(step)
                    snap('motion'+str(i)+'_'+str(step),(time.monotonic()-start)*1000,moving=i if step<32 else None)
                if step==32:break
                g.qmp('cont')
                next_sample(lambda:newer(step))
            assert len(sequence)>=3 and sequence==sorted(set(sequence))
            print('PASS animation',i,startval,target,sequence)
            return
        if k in ('left','right','backspace','delete','ret','home','end','f4') or len(k)==1:
            assert b.q(g,p,STATE+16)-before[2]==272*104,k
            samples.append(ms)
        if k=='f12':
            service_maps(g,p,fault)
            assert b.q(g,p,STATE+40)==int(fault)
        snap(save or k,ms,bool(save))
    key('f7',value={5:1})
    key('left','Hello বাংলা',15)
    key('backspace','Hello লা',6)
    key('delete','Hello ')
    key('f3',value={2:1});key('a','Hello A')
    key('f3',value={2:0});key('f7','Hello বাংলা',value={5:0})
    key('f4','Hello বাংলা',21,0,save='selection')
    key('f2',value={0:1});key('a','া')
    key('backspace','')
    key('k','ক');key('semicolon','ক্');key('x','ক্ষ')
    key('left','ক্ষ',0);key('right','ক্ষ');key('backspace','')
    word=''
    for code,ch in [('b','ব'),('a','া'),('backslash','ং'),('l','ল'),('a','া')]:
        word+=ch;key(code,word)
    key('f8');key('left',word,9,15)
    key('f2',value={0:0});key('a','বাংa');key('backspace','বাং')
    key('f4','বাং',9,0)
    word=''
    for ch in 'hello world hello':
        word+=ch;key('spc' if ch==' ' else ch,word)
    key('ret',word+'\n');key('z',word+'\nz',save='scroll')
    key('home',word+'\nz',0);key('end',word+'\nz')
    key('up',value={4:90});key('f6',value={1:0});key('f5')
    key('tab')
    key('f2',value={0:1});key('spc','কর্ম তালিকা ');key('k','কর্ম তালিকা ক')
    key('f7',value={5:1,4:100});key('down',value={4:90});key('f5')
    key('f12',save='recovery')
    key('backspace','কর্ম তালিকা ')
    key('tab');key('a',word+'\nza')
    import statistics
    print('PASS',len(frames),'full VGA and back-buffer comparisons, keys',model.calls,
          'single-editor damage',len(samples),'median ms',round(statistics.median(samples),2),
          'range',round(min(samples),2),round(max(samples),2))
def run(n=4,fault=False,artifacts=False):
    mod,ps=packages()
    with tempfile.TemporaryDirectory() as state,profile():
        assert m.nv(state,mod)==m.genesis(mod)
        disk=t.run(n,mod,ps,medium('catalog36',ps),'catalog36',{},state)
        raw=medium('desktop36',ps,disk)
        efi,labels=z.image(mod,'desktop36',fault)
        v.c.EFI=efi;v.c.IMG=f.k.disk(efi);v.c.READY=v.READY
        print('desktop36',n,'fault',fault,len(efi),t.sha(efi),flush=True)
        with m.attach(state),t.guest(n),contextlib.closing(v.Guest(256,False,initial=raw)) as g:
            magic,p,_,entry=struct.unpack('<8sQQQ',g.wait());assert magic==b'PZLIVE02'
            with patch.object(b,'SIZE',END):er,size,hs,sections=b.pe()
            base=entry-er
            assert p==base+sections['.data'][1]
            check(g,p,v.c.poll_bounds(base,sections),mod,ps,n,fault,artifacts)
            for name in ('.text','.rdata'):
                vs,va,rs,ro,_=sections[name]
                assert g.memory(base+va,min(vs,rs))==efi[ro:ro+min(vs,rs)]
            t.memory(g,p,n,base,sections,size)
            assert g.disk.read_bytes()==raw
            gen,cat=m.snapshot(raw)
            assert gen==4 and g.memory(p+0x388000,5120)==cat
        assert m.nv(state)==m.sha(cat[16:48]+m.sha(cat))
        print('PASS desktop36',n,'fault',fault,'unchanged disk and TPM',t.sha(raw))
if __name__=='__main__':run(int(sys.argv[1]),'--fault' in sys.argv,'--artifacts' in sys.argv)
