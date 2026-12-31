"""R38 end-to-end VM checks. Only QMP inputs, device changes and observations."""
from lab38 import *
from reference37 import Model37,GLYPHS,HINTS,rgb,ImageDraw
import zlib,wave,statistics

class Model(Model37):
    pointer=None
    def image(self):
        with patch.object(sys.modules['reference37'],'HINTS',[
            'F5 audio  F6 stop  F7 loop  F8 reset  Enter open' if i==1 else
            'F2 NVMe save  F4 load  Enter PZFS save  Esc back' if i==9 else s for i,s in enumerate(HINTS)]):
            im=super().image()
        draw=ImageDraw.Draw(im)
        if self.mode:
            x=52+7*10
            draw.rectangle((x,406,x+6,412),fill=rgb(0x12283f))
            for y,bits in enumerate(bytes.fromhex(GLYPHS['8'])):
                for i in range(5):
                    if bits&(16>>i):draw.point((x+i,406+y),fill=rgb(0xabc3d9))
        if self.pointer:
            x,y=self.pointer
            for dx,dy,width,height,c in [(0,0,3,15,0x07111e),(0,0,12,3,0x07111e),(1,1,1,13,0xffd58a),
                                         (1,1,10,1,0xffd58a),*[(k,k,3,3,0xffd58a) for k in (3,6,9)]]:
                draw.rectangle((x+dx,y+dy,x+dx+width-1,y+dy+height-1),fill=rgb(c))
        return im

def sector(text):
    raw=(b'PZNOTE38'+struct.pack('<II',len(text),0)+text.encode()).ljust(508,b'\0')
    return raw+struct.pack('<I',zlib.crc32(raw))

def verify_dma(g,p,slots):
    def mem(off,length):return g.memory(p+D+off,length)
    def u(off):return struct.unpack('<I',mem(off,4))[0]
    assert u(0x40)==1 and u(0x80)==1 and u(0xc0)==9
    assert u(0x100)==u(0x180)==9 and (u(0x110),u(0x190))==(1,2)
    assert mem(0x1000,4096)==struct.pack('<I',p+D+0x2002)*1024
    for i in range(2):
        assert u(0x210c+16*i)==p+D+0x3000+16*i
        assert u(0x2014+16*i) in (1,p+D+0x2100+16*i)
    for off in (0x5000,0x7000):
        for i in range(16):
            rec=mem(off+64*i,64)
            if not any(rec):continue
            a1,a2=struct.unpack_from('<QQ',rec,24)
            assert a2==0 and a1 in [0,*[p+D+x for x in (0x7000,0x8000,0x9000,0xa000,0xb000)]]
    # Walk each active user half from its real CR3. No user page aliases
    # any of the 24 reserved pages, the high NVMe BAR or the supervisor tree.
    phys=b.q(g,p,D+32)
    for slot in [0,1,*slots]:
        root=p+0x375000+slot*0x7000 if slot<2 else b.row(g,p,slot)[13]
        def walk(addr,level):
            assert not p+D<=addr<p+LIMIT
            for n,x in enumerate(t.qwords(g,addr,512)):
                if not x:continue
                if level==4 and n==0:
                    assert x&7==3
                    continue
                assert x&5==5 and not x&128
                child=x&0xffffffffff000
                assert not p+D<=child<p+LIMIT and not phys<=child<phys+16384
                if level>1:walk(child,level-1)
        walk(root,4)
    print('PASS supervisor-only DMA and MMIO, USB descriptors, NVMe PRPs, user slots',[0,1,*slots],flush=True)

class Test:
    def __init__(self,g,p,bounds,ps,raw,save=False):
        self.g,self.p,self.bounds,self.ps,self.save=g,p,bounds,ps,save
        self.model=Model(check37.Trial(g,p,bounds,ps,raw,False,False).records)
        self.times=[];self.frames=[];self.xy=(320,240)
        self.draw('boot','launcher')
    def u(self,off):
        return struct.unpack('<I',self.g.memory(self.p+D+off,4))[0]
    def draw(self,label,name=None):
        g,p,model=self.g,self.p,self.model
        data=g.memory(p+M,1024)
        x=struct.unpack_from('<14I',data,128)
        assert x[0]==model.mode and x[2]==model.directory and x[3]==len(model.listing()),(label,x,model.listing())
        assert data[256:256+x[4]]==model.textbox.encode() and x[12]==model.point
        history=[data[768+32*i:800+32*i].rstrip(b'\0').decode() for i in range(x[10])]
        assert history==model.history,(history,model.history)
        assert b.q(g,p,STATE+72)==0
        assert b.q(g,p,LIVE)==(len(model.order)<<32)+(model.order[-1] if model.order else 0)
        assert g.memory(p+LIVE+32,14)==bytes(model.order).ljust(14,b'\0')
        assert g.memory(p+SIDE,16384)==g.memory(p+FROZEN,16384)
        try:digest=old.screens(g,p,model,label,False)
        except AssertionError:
            model.image().save('/tmp/ref38.png')
            Image.open(g.base/'frame.ppm').save('/tmp/got38.png')
            raise
        if name and self.save:
            with Image.open(g.base/'frame.ppm') as im:im.save(HERE/(name+'.png'))
        self.frames.append(digest)
        print('VGA',len(self.frames),label,model.mode,history[:1],digest,flush=True)
    def step(self,key,mode=None,event=None,text=None,order=None,cursor=None,name=None):
        g,p,model=self.g,self.p,self.model
        if mode is not None:
            model.mode=mode;model.textbox='';model.point=model.cursor=0
        if order is not None:model.order=order
        if event:model.event(event)
        if cursor is not None:model.cursor=cursor
        if text is not None:model.textbox=text;model.point=len(text)
        before=self.u(8);frames=b.q(g,p,STATE+8)
        def send(kind,**data):g.qmp('input-send-event',events=[dict(type=kind,data=data)])
        start=time.monotonic()
        g.qmp('cont')
        if isinstance(key,tuple):
            x,y=self.xy
            for axis,delta in [('x',key[0]-x),('y',key[1]-y)]:
                while delta:
                    step=max(-110,min(110,delta))
                    send('rel',axis=axis,value=step);delta-=step
            model.pointer=self.xy=key
            label='move-%s-%s'%key
        elif key=='click':
            label=key
            for down in (True,False):
                send('btn',button='left',down=down)
                if down:time.sleep(.065)
        else:
            label=key
            for down in (True,False):
                send('key',down=down,key={'type':'qcode','data':key})
                if down:time.sleep(.065)
        def ready():
            if self.u(8)<before+10 or b.q(g,p,STATE+8)<=frames:return False
            if not self.u(0x54) and key=='f9' and self.u(0x40) and self.u(0x100)!=9:return False
            if isinstance(key,tuple) and (self.u(0x64),self.u(0x68))!=key:return False
            if key=='click' and self.u(0x60):return False
            if key=='f8' and self.u(0x40) and self.u(0x180)!=9:return False
            if any([b.q(g,p,STATE),b.q(g,p,LIVE+24),b.q(g,p,w.Q),b.q(g,p,w.Q+128),self.u(0x13a),self.u(0x13c)]):return False
            if b.q(g,p,LIVE)!=(len(model.order)<<32)+(model.order[-1] if model.order else 0):return False
            if not all(m.hb(g,p,i)>=8 for i in model.order):return False
            return not b.q(g,p,M+0x98)&0xffffffff
        old.ready(g,p,self.bounds,ready)
        self.times.append((time.monotonic()-start)*1000)
        self.draw(label,name)
    def files(self):
        self.step('f9',2)
        self.step('down',cursor=1)
        self.model.item=6
        self.step('ret',9,text='focus')
    def hotplug(self,kind,port):
        g,p=self.g,self.p
        ident='keys38' if port==1 else 'mouse38'
        record=0x100+128*(port-1)
        before=self.u(0x4c)
        g.qmp('device_del',id=ident);g.qmp('cont')
        old.ready(g,p,self.bounds,lambda:self.u(record)==0 and self.u(0x4c)==before+1 and not b.q(g,p,STATE) and not b.q(g,p,LIVE+24))
        assert self.u(0x2004+port*16)==1
        assert ident not in g.qmp('human-monitor-command',**{'command-line':'info usb'})
        if port==2:self.model.pointer=None
        self.draw('removed-'+ident)
        g.qmp('device_add',driver=kind,id=ident,bus='host38.0',port=str(port));g.qmp('cont')
        old.ready(g,p,self.bounds,lambda:self.u(record)==9 and self.u(record+16)==port)
        print('PASS reattached',ident,'enumerations',self.u(0x48),'detach count',self.u(0x4c))
    def main(self,path):
        g,p,model,s=self.g,self.p,self.model,self.step
        verify_dma(g,p,[])
        ps2=b.q(g,p,0x1990a8)
        s((230,170),name='pointer');s('click',0,'Application launched',order=[2])
        t.live(g,p,2,self.ps[NAMES[0]])
        s((90,12));s('click',1);s((241,203));s('click',0,'Application launched',order=[2,3])
        t.live(g,p,3,self.ps[NAMES[1]])
        s((155,101));s('click',order=[3,2],name='focus')
        s((80,352));model.values[2][5]=1
        s('click',event='Notes / captured',name='action')
        verify_dma(g,p,[2,3])
        s('f1',1)
        s('f5',event='Playing stereo PCM')
        g.qmp('cont')
        old.ready(g,p,self.bounds,lambda:self.u(0x88)==1 and self.u(0x80)==1)
        assert self.u(0x8c)&7==7
        pcm=struct.pack('<8192h',*[y for i in range(4096,0,-1) for y in ((-4*i,4*i) if i&32 else (4*i,-4*i))])
        assert g.memory(p+D+0xd000,16384)==pcm
        assert list(struct.iter_unpack('<II',g.memory(p+D+0xc000,80)))==[(p+D+0xd000+2048*i,1024) for i in range(10)]
        s('f6',event='PCM stopped')
        self.files()
        s('f4',event='Invalid NVMe record')
        for ch in '38':s(ch,text=model.textbox+ch)
        s('f2',event='NVMe saved and verified',name='save')
        s('x',text='focus38x')
        s('f4',event='NVMe loaded / Enter saves',text='focus38')
        for i in range(4):s('f2',event='NVMe saved and verified')
        assert self.u(0xe0)==5 and self.u(0xe4)==1
        assert (self.u(0x210),self.u(0x214),self.u(0x218))==(2,2,0)
        print('PASS SQ/CQ wrap, command completions',self.u(0xcc),'phase',self.u(0x218))
        expected=fixture38()[:4096]+sector('focus38')+fixture38()[4608:]
        assert (path/'nv.img').read_bytes()==expected
        s('x',text='focus38x')
        model.pointer=None;self.xy=(320,240)
        s('f8',event='Controller reset requested')
        assert self.u(0x34)==2 and self.u(0xd8)==2
        s('f4',event='NVMe loaded / Enter saves',text='focus38',name='loaded')
        s((440,300));self.hotplug('usb-mouse',2);self.hotplug('usb-kbd',1)
        assert self.u(0x48)==6 and not self.u(0x50)
        s('f1',1)
        s((170,18));s('click',2)
        before=self.frames[-1]
        s('f12',name='recovery')
        assert before==self.frames[-1] and b.q(g,p,STATE+32)==1
        assert self.u(0x58)>=1 and self.u(0x54)>0 and b.q(g,p,0x1990a8)==ps2==0
        verify_dma(g,p,[2,3])
        print('PASS USB makes, pointer reports, clicks, PS/2',self.u(0x54),self.u(0x58),self.u(0x5c),ps2)
        print('PASS desktop',len(self.frames),'frames, median observation ms',round(statistics.median(self.times),2),'disk',t.sha(expected))
        return expected,pcm
    def cold(self):
        self.files()
        self.step('f4',event='NVMe loaded / Enter saves',text='focus38',name='cold')
        assert self.u(0xe4)==1 and self.u(0xe0)==0
        print('PASS cold read after restart',len(self.frames),'frames')
def execute(n,save=False):
    mod,ps=packages()
    with tempfile.TemporaryDirectory() as tmp,profile():
        path=Path(tmp);state=str(path/'tpm');Path(state).mkdir()
        assert m.nv(state,mod)==m.genesis(mod)
        installed=t.run(n,mod,ps,medium('catalog36',ps),'catalog36',{},state)
        nv=m.nv(state);raw=desktop_media(installed)
        (path/'nv.img').write_bytes(fixture38())
        with boot38(path,n,mod,raw,state,fault=n==4) as (g,p,bounds):
            expected,pcm=Test(g,p,bounds,ps,raw,save).main(path)
            assert b.q(g,p,STATE+40)==int(n==4)
        with wave.open(str(path/'out.wav')) as wav:
            assert wav.getparams()[:3]==(2,2,48000)
            samples=wav.readframes(wav.getnframes())
            assert samples.count(pcm)==1 and not any(samples.replace(pcm,b'')),(len(samples),samples[:20])
            print('PASS stereo output',len(pcm),t.sha(pcm),'total WAV frames',len(samples)//4)
        assert m.nv(state)==nv
        with boot38(path,n,mod,raw,state) as (g,p,bounds):
            Test(g,p,bounds,ps,raw,save).cold()
        assert (path/'nv.img').read_bytes()==expected and m.nv(state)==nv
        print('PASS hardware38',n,'PZFS + catalog and TPM unchanged',t.sha(raw))
if __name__=='__main__':execute(int(sys.argv[1]),'--artifacts' in sys.argv)
