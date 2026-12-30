"""Independent record and full-frame compositor oracle; external verification only."""
import ctypes as C,mmap,struct,random,hashlib
from functools import lru_cache
import text_check as t
W=640;H=480;CTL=0x1a7000;WINS=0x1a8000;FB=0x1b0000;MAIL=0x199000+176
KEYS={'tab':15,'right':0x14d,'down':0x150,'equal':13,'minus':12,'esc':1,'2':3,'1':2,'left':0x14b,'up':0x148}
class Model:
    def __init__(self):
        self.c=[2,0,0,0,0,0,0,0,0,0,0,0,0]
        self.r=[[1,1,40,64,352,240,1,0],[2,1,260,156,344,240,2,0]]
    def event(self,seq,key,flags):
        c=self.c
        if seq<=c[5]:c[4]+=1;return 0
        c[5]=seq;c[11]=key;c[12]=flags
        i=c[0];r=self.r[i-1] if i else None
        count=None
        if flags==5 and r and key in (0x14b,0x14d,0x148,0x150):
            x,y,w,h=r[2:6];xx=x;yy=y
            if key==0x14b:xx=max(12,x-16)
            if key==0x14d:xx=min(628-w,x+16)
            if key==0x148:yy=max(64,y-16)
            if key==0x150:yy=min(416-h,y+16)
            if (xx,yy)!=(x,y):r[2:4]=[xx,yy];count=6
        elif flags==1:
            if key in (12,13) and r:
                x,y,w,h=r[2:6];dd=16 if key==13 else -16
                ww=max(224,min(628-x,w+dd));hh=max(160,min(416-y,h+dd))
                if (ww,hh)!=(w,h):r[4:6]=[ww,hh];count=7
            elif key==1 and r:
                r[1]=0;c[0]=3-i if self.r[2-i][1] else 0;count=8
            elif key==15 and r and self.r[2-i][1]:
                c[0]=3-i;count=10
            elif key in (2,3):
                new=key-1;rr=self.r[new-1]
                if not rr[1]:rr[1]=1;c[0]=new;count=9
                elif i!=new:c[0]=new;count=10
        if count is None:c[4]+=1;return 0
        c[count]+=1;c[1]+=1;c[3]+=1;return 1
    def rendered(self):self.c[2]+=1
    def key(self,name):
        k=KEYS[name];f=5 if k>255 else 1
        changed=self.event(self.c[5]+1,k,f)
        if changed:self.rendered()
        assert not self.event(self.c[5]+1,k,f+1)
    def records(self,control,records):
        assert control==(b'PZWND001',*self.c),(control,self.c)
        assert records==[tuple(r) for r in self.r],(records,self.r)
    def frame(self):return frame(self.r,self.c[0])
@lru_cache(None)
def text(s,w,fg,bg):
    ret,_,pix=t.oracle(*refs,s.encode(),w,48,fg,bg)
    assert ret==0,(s,w,ret)
    return pix
refs=t.refs()
def frame(records,focus):
    bg=0x132438;bar=0x192f43;accent=0x58c7ad;line=0x345167;fg=0xf0f6fb;muted=0xb2cbda
    panel=0x203b50;o=bytearray(W*H*4)
    def rect(x,y,w,h,col):
        l=max(0,x);r=min(W,x+w);lo=max(y,0);hi=min(H,y+h)
        if r<=l or hi<=lo:return
        pix=struct.pack('<I',col)*(r-l)
        for row in range(lo,hi):o[(row*W+l)*4:(row*W+r)*4]=pix
    def txt(s,x,y,w,f,b):
        pix=text(s,w,f,b)
        for row in range(48):
            k=((y+row)*W+x)*4;o[k:k+w*4]=pix[row*w*4:(row+1)*w*4]
    rect(0,0,W,H,bg);rect(0,0,W,56,bar);rect(0,54,W,2,accent);rect(14,17,11,22,accent)
    txt('Project Zero',32,4,240,fg,bar);txt('Desktop',470,4,156,muted,bar)
    rect(12,62,616,1,line);rect(12,419,616,1,line);rect(0,424,W,56,bar);rect(0,424,W,2,accent)
    for i,x,w,s in ((1,12,150,'1 System'),(2,170,126,'2 Keys')):
        c=0x273448 if not records[i-1][1] else (0x285f70 if focus==i else 0x34495e)
        rect(x,428,w,48,c);txt(s,x+4,428,w-8,fg,c)
    txt('Tab focus',306,428,150,muted,bar);txt('Esc close',466,428,160,muted,bar)
    for i in ([3-focus,focus] if focus else []):
        _,visible,x,y,w,h,_,_=records[i-1]
        if not visible:continue
        title=0x285f70 if focus==i else 0x34495e
        rect(x+6,y+6,w,h,0x0d1b29);rect(x,y,w,h,0x43647c);rect(x+1,y+1,w-2,h-2,panel)
        rect(x+1,y+1,w-2,48,title);rect(x+1,y+1,3,48,accent)
        rect(x+w-29,y+12,20,24,0xb84a59)
        for k in range(5):
            rect(x+w-24+2*k,y+19+k*2,3,3,fg);rect(x+w-16-2*k,y+19+k*2,3,3,fg)
        rect(x+12,y+52,w-24,2,line)
        s=('System','x86-64','Record OS','বাংলা') if i==1 else ('Controls','Arrows move','+/- resize','1/2 reopen')
        txt(s[0],x+10,y+1,184,fg,title);txt(s[1],x+12,y+54,200,fg,panel);txt(s[2],x+12,y+106,200,muted,panel)
        if h>=208:txt(s[3],x+12,y+158,200,accent,panel)
    return bytes(o)
def compare(model,control,records,data):
    model.records(control,records)
    wanted=model.frame()
    assert data==wanted,('frame mismatch',hashlib.sha256(data).hexdigest(),hashlib.sha256(wanted).hexdigest(),next((i for i,(a,b) in enumerate(zip(data,wanted)) if a!=b),None))
def native():
    import window as wm
    from text_assets import emit as te,rodata
    from text_check import map_bytes,Bytes,align,P,Q
    a=Bytes()
    for label in ('wm_init','wm_input','wm_render','text_init_core'):
        a.l('host_'+label);a.h('4157 4989ff');a.r('e8',label);a.h('415f c3')
    a.l('host_rect');a.h('4157 4989ff 488b06 488b5608 488b4e10 4c8b4620 488b7618');a.r('e8','wm_rect');a.h('415f c3')
    wm.emit(a);te(a)
    # Host test substitutes only privileged CLI/POPF wrapper with identical text core.
    a.fix=[(off,'text_draw_core' if lab=='text_draw' else lab) for off,lab in a.fix]
    ro=align(4096+len(a.raw),4096);blob=rodata(a,b'',ro,wm.rodata);code=a.finish()
    img=map_bytes(bytes(4096)+code+bytes(ro-4096-len(code))+blob)
    ram=mmap.mmap(-1,0x372000,prot=3);ptr=C.addressof(C.c_char.from_buffer(ram));typ=C.CFUNCTYPE(C.c_int64,P)
    init,inp,render,ti=(typ(img+a.labels['host_'+k]) for k in ('wm_init','wm_input','wm_render','text_init_core'))
    rect=C.CFUNCTYPE(C.c_int64,P,P)(img+a.labels['host_rect'])
    assert ti(ptr)==0;assert init(ptr)==0;assert init(ptr)==-22
    m=Model()
    def records():
        return struct.unpack_from('<8s13Q',ram,CTL),[struct.unpack_from('<8Q',ram,WINS+i*64) for i in range(2)]
    def validate():
        got=render(ptr);assert got==0,('render result',got)
        m.rendered();compare(m,*records(),ram[FB:FB+W*H*4])
    validate()
    rng=random.Random(31)
    events=[(k,5 if k>255 else 1) for k in (15,0x14d,0x150,13,12,1,3,15,0x14b,0x148,1,1,2)]
    for k in (0x14b,0x148,13,0x14d,0x150,12):events.extend([(k,5 if k>255 else 1)]*45)
    events.extend([(rng.choice([1,2,3,12,13,15,0x14b,0x14d,0x148,0x150,55]),rng.choice([1,2,5,6])) for _ in range(600)])
    checked=0
    for seq,(k,f) in enumerate(events,1):
        struct.pack_into('<4Q',ram,MAIL,seq,k&0xff,k,f)
        want=m.event(seq,k,f);got=inp(ptr);assert want==got,(seq,k,f,want,got)
        m.records(*records())
        if got:validate();checked+=1
        elif seq%20==0:validate()
    struct.pack_into('<4Q',ram,MAIL,len(events),1,1,1)
    assert inp(ptr)==m.event(len(events),1,1)==0;m.records(*records())
    original=bytes(ram[WINS:WINS+128]);struct.pack_into('<Q',ram,WINS+16,2**64-1)
    before=ram[FB:FB+W*H*4];assert render(ptr)==-22 and inp(ptr)==0 and ram[FB:FB+W*H*4]==before
    ram[WINS:WINS+128]=original
    print('PASS native WM initial +',len(events),'typed events and',checked,'changed renders; duplicate/corrupt record refusal; full pixels and record oracle; sha256',hashlib.sha256(m.frame()).hexdigest())
    rng=random.Random(77);S=W*H*4
    tests=[(-5,-5,10,10),(-20,0,10,5),(635,477,10,10),(0,0,0,8),(-2**63,0,2**63-1,1),(639,479,2**63-1,2**63-1)]
    tests.extend((rng.randrange(-200,800),rng.randrange(-200,650),rng.randrange(-10,900),rng.randrange(-10,750)) for _ in range(100))
    for x,y,w,h in tests:
        ram[FB-8:FB+S+8]=b'Z'*(S+16);wanted=bytearray(b'Z'*S)
        l=max(x,0);r=min(x+w,W);lo=max(y,0);hi=min(y+h,H)
        if r>l and hi>lo and w>0 and h>0:
            row=bytes.fromhex('56341200')*(r-l)
            for yy in range(lo,hi):wanted[(yy*W+l)*4:(yy*W+r)*4]=row
        args=(Q*5)(x,y,w,h,0xff123456);assert rect(ptr,args)==0
        assert ram[FB:FB+S]==wanted and ram[FB-8:FB]==ram[FB+S:FB+S+8]==b'Z'*8,(x,y,w,h)
    print('PASS native clipped signed rectangle',len(tests),'edge, giant, randomized cases; both boundary canaries')
if __name__=='__main__':native()
