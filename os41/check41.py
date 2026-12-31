"""Independent, read-only display oracle and real input/device fault trials."""
from lab41 import *
import sys
from svga41 import BACK
from check40 import T1

def commands(src,k,rect):
    # Reconstruct exactly what the physical consumer should have drained.
    x,y,w,h=rect
    assert 0<=x<x+w<=640 and 0<=y<y+h<=480
    last=None;words=[];fills=copies=0
    for j in range(y,y+h):
        line=src[(j*640+x)*4:(j*640+x+w)*4]
        if line==line[:4]*w:
            words.extend((2,int.from_bytes(line[:4],'little'),x*k,j*k,w*k,k))
            fills+=1
        elif line==last:
            words.extend((3,x*k,(j-1)*k,x*k,j*k,w*k,k))
            copies+=1
        elif k==2:
            words.extend((3,x*k,j*k,x*k,j*k+1,w*k,1))
            copies+=1
        last=line
    words.extend((1,x*k,y*k,w*k,h*k))
    return struct.pack('<%dI'%len(words),*words),fills,copies

class Screen(Trial):
    checked=accelerated=partial=0
    def reg(self,i):return self.u(G+i)
    def quad(self,i):return b.q(self.g,self.p,G+i)
    def device(self,addr,n):
        f=self.g.base/'device.bin'
        self.g.qmp('pmemsave',val=addr,size=n,filename=str(f))
        raw=f.read_bytes()
        assert len(raw)==n
        return raw
    def frame(self,name='',mode=None,scale=None):
        self.wait(lambda:not self.u(STATE) and not self.u(LIVE+24),'present')
        self.stop()
        g,p=self.g,self.p
        k=self.reg(24);active=self.reg(12)
        assert k in (1,2) and (scale is None or k==scale),(k,scale)
        assert mode is None or mode==active,(name,mode,active)
        assert self.u(VIDEO+8)==1 and self.quad(64)+self.quad(72)==b.q(g,p,VIDEO+72)
        assert not self.u(STATE+40) and self.quad(104)>0
        size=(640*k,480*k)
        assert t.qwords(g,p+VIDEO+32,5)==(*size,32,2560*k,1228800*k*k)
        raw=g.memory(p+BACK,1228800)
        ref=Image.frombytes('RGB',(640,480),raw,'raw','BGRX').resize(size,Image.Resampling.NEAREST)
        fn=g.base/'screen.ppm'
        g.qmp('screendump',filename=str(fn))
        with Image.open(fn) as im:
            assert im.size==size,(name,im.size,size)
            seen=im.convert('RGB').tobytes()
            assert seen==ref.tobytes(),(name,'scanout',t.sha(seen),t.sha(ref.tobytes()),active)
            if name and '--artifacts' in sys.argv:im.save(HERE/(name+'.png'))
        mem=self.device(self.quad(32),1228800*k*k)
        assert Image.frombytes('RGB',size,mem,'raw','BGRX').tobytes()==seen
        rect=struct.unpack('<4I',g.memory(p+G+128,16))
        if rect[2:]!=(640,480):self.partial+=1
        if self.reg(8):
            ring=self.device(self.quad(16),65536)
            pos=self.reg(56)
            assert 256<=pos<65536 and pos%4==0
            assert struct.unpack_from('<4I',ring)==(256,65536,pos,pos)
            if active==1:
                expected,fills,copies=commands(raw,k,rect)
                assert len(expected)==self.reg(120)<=13460
                assert (ring[pos:]+ring[256:pos])[-len(expected):]==expected
                assert g.memory(p+G+0x5000,len(expected))==expected
                assert (fills,copies)==(self.reg(152),self.reg(156))
                self.accelerated+=1
        self.checked+=1
        if name:print('SCREEN',name,k,active,t.sha(seen),'damage',*rect,flush=True)
        self.start()
        return t.sha(seen)
    def send(self,key,down):
        event={'type':'key','data':{'down':down,'key':{'type':'qcode','data':key}}}
        self.g.qmp('input-send-event',events=[event])
    def timed(self,key):
        # Start on an idle launcher. Time key submission through first observed
        # completed frame. Key release and post-frame settling are independent.
        assert self.u(M+128)==1 and not self.u(STATE) and not self.u(LIVE+24)
        before=self.u(STATE+8);serial=self.u(M+192)
        start=time.monotonic()
        self.send(key,True)
        down=True
        while self.u(STATE+8)==before:
            now=time.monotonic()
            if down and now-start>=.065:
                self.send(key,False);down=False
            if now-start>8:raise TimeoutError('frame completion')
            time.sleep(.001)
        observed=time.monotonic()-start
        if down:
            time.sleep(max(0,.065-observed))
            self.send(key,False)
        beat=self.u(M+64)
        self.wait(lambda:self.u(M+64)>=beat+4 and not self.u(w.Q) and not self.u(LIVE+24),'settle')
        assert self.u(M+192)==serial+1 and self.u(STATE+8)==before+1
        return round(observed*1000,3)
    def batch(self,k,backend):
        elapsed=[];ticks=[];full=[]
        for key in ['down','up']*4:
            count=self.quad(64+8*(1-backend))
            elapsed.append(self.timed(key))
            self.frame(mode=backend,scale=k)
            assert self.quad(64+8*(1-backend))>count
            ticks.append(self.quad(104));full.append(self.quad(176))
            assert full[-1]>=ticks[-1]>0
        print('TIMING',k,backend,'key_ms',*elapsed,'present_tsc',*ticks,'frame_tsc',*full,flush=True)
    def isolation(self):
        self.stop()
        g,p=self.g,self.p
        forbidden=set(range(p+NET,p+gpu.LIMIT,P))|set(range(self.quad(32),self.quad(32)+1200*P,P))
        if self.quad(16):forbidden.update(range(self.quad(16),self.quad(16)+65536,P))
        count=0
        def walk(addr,depth):
            nonlocal count
            assert addr not in forbidden
            for j,val in enumerate(t.qwords(g,addr,512)):
                if not val:continue
                if depth==4 and not j:
                    assert val&7==3 and val&~32==b.q(g,p,0x123000)&~32
                    continue
                assert val&5==5 and not val&128
                target=val&0xffffffffff000
                assert target not in forbidden
                if depth>1:walk(target,depth-1)
                else:
                    assert not slot or not p+BACK<=target<p+BACK+1228800
                    count+=1
        for slot in range(4):
            walk(p+0x375000+0x7000*slot if slot<2 else b.row(g,p,slot)[13],4)
            record=t.qwords(g,p+0x374000+slot*256,32)
            assert record[26]==51 and record[29]==43 and record[27]&0x3202==0x202,(slot,record[25:30])
        print('PASS four active user trees,',count,'leaves, IOPL zero, GPU pages excluded')
        self.start()
    def fault(self):
        self.stop()
        port=self.reg(8)
        def io(cmd):return self.g.qtest(cmd)
        io(f'outl {port} 20')
        assert io(f'inl {port+1}')==1
        io(f'outl {port+1} 0')
        assert io(f'inl {port+1}')==0
        self.start()
    def run(self,raw,svga):
        self.setup(raw)
        assert self.g.memory(self.p+G,8)==b'PZGPU041' and bool(self.reg(8))==svga
        k=2 if svga else 1
        self.frame('launcher' if svga else 'standard',scale=k)
        self.key('down');self.frame('active' if svga else '',int(svga),k)
        self.key('up')
        if svga:
            self.batch(2,1)
            assert self.quad(96)>0 and self.quad(80)>0 and self.quad(88)>0
            self.key('g');self.frame('cpu',0,2)
            self.batch(2,0)
            self.key('s');self.frame('small',0,1)
            self.batch(1,0)
            self.key('g');self.frame(scale=1)
            self.batch(1,1)
        else:
            for key in ('r','g'):
                self.key(key)
                assert self.g.memory(self.p+M+768,15)==b'GPU unavailable'
                assert self.reg(28)==1
            self.batch(1,0)
        self.key('s');self.frame('scaled' if svga else 'vga2',scale=2)
        self.select(0);self.apply(T1)
        self.launch(2,1)
        self.grant(2);self.submit(2);self.result(check39.GOAL)
        assert self.srv.peer.inbox==[check39.GOAL]
        gen=self.launch_app(2,3,T1,0)
        self.frame('desktop' if svga else 'legacy',int(svga),2)
        self.key('up',True);assert self.app(3,T1,1)==gen
        self.frame('damage' if svga else '',int(svga),2)
        self.isolation()
        if svga:
            epoch=self.reg(28)
            assert self.reg(44)==self.reg(48)==0
            self.fault()
            self.key('up',True);assert self.app(3,T1,2)==gen
            self.frame('fallback',0,2)
            assert self.reg(44)==self.reg(48)==1 and self.reg(28)==epoch+1 and self.reg(56)==256
            print('PASS CONFIG_DONE loss, automatic CPU recovery, live application state')
            before=self.quad(64)
            self.menu();self.key('r');self.frame(scale=2)
            self.key('down');self.frame('reset',1,2)
            assert self.reg(40)==1 and self.reg(28)==epoch+2 and self.quad(64)>before
            self.key('esc')
            assert self.app(3,T1,2)==gen
            self.key('up',True);assert self.app(3,T1,3)==gen
            ref=self.frame('resumed',1,2)
            # ui_reset increments the restart counter before clearing BACK.
            # Wait for the replacement to present before sampling its pixels.
            restarts=self.u(STATE+32)
            frames=self.u(STATE+8)
            self.send('f12',True);time.sleep(.065);self.send('f12',False)
            self.wait(lambda:self.u(STATE+32)==restarts+1 and self.u(STATE+8)>frames,
                      'compositor restart and presentation')
            assert self.frame(mode=1,scale=2)==ref
            self.menu();self.key('g');self.key('esc')
            assert self.app(3,T1,3)==gen and self.frame(mode=0,scale=2)==ref
            print('PASS compositor restart and forced CPU mode preserve identical two-application pixels')
            assert self.reg(44)==self.reg(48)==1
        else:
            assert self.quad(64)==self.quad(80)==self.quad(88)==self.reg(40)==0
        self.check();self.stop()
        print('COUNTS checked accelerated partial GPU CPU fills copies wraps probes pending',self.checked,self.accelerated,self.partial,
              *[self.quad(i) for i in (64,72,80,88,96)],self.reg(144),self.reg(148))
        assert self.partial>0

def trace(path):
    with (path/'device.log').open('rb') as src:
        rows=[r for r in src if r.startswith(b'vmware_')]
    def total(s):return sum(r.startswith(s) for r in rows)
    sync=total(b'vmware_value_write index 21, value 0x1')
    disable=total(b'vmware_value_write index 1, value 0x0')
    assert sync>20 and disable>=6
    for mode in (b'1280x960',b'640x480'):assert total(b'vmware_setmode '+mode)
    print('PASS SVGA device trace writes SYNC',sync,'disable',disable,'records',len(rows),t.sha(b''.join(rows)))
def run(path,n,svga):
    mod,ps=packages()
    state,raw=install(path,n,mod,ps)
    drive=path/'nv.img'
    data=dist.media([ps[k] for k in dist.FILES])
    drive.write_bytes(data)
    with Service() as srv,session41(path,n,mod,raw,state,srv,svga) as args:
        x=Screen(*args,ps,srv);x.run(raw,svga)
    assert drive.read_bytes()==data and m.nv(state)==x.oracle.digest()
    if svga:trace(path)
    print('PASS R41',n,'vCPUs','SVGA II' if svga else 'standard VGA','disk',t.sha(x.oracle.raw),'TPM',x.oracle.digest().hex())
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,profile():run(Path(tmp),int(sys.argv[1]),'--vga' not in sys.argv)
