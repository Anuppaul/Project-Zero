"""Independent event-state and pixel oracle, native SDK consumer checks."""
import ctypes as C,mmap,struct,sys,json,random,subprocess
from pathlib import Path
from window import SCENE,W,HGT
H=Path(__file__).resolve().parent
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64;maps=[]
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0;maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def pack(rs):return b''.join(struct.pack('<8I',*r) for r in rs)
def unpack(b):return [list(r) for r in struct.iter_unpack('<8I',b)]
def oracle(rs,event):
    rs=[list(r) for r in rs];t,x,y=event;n=len(rs);action=0
    focus=next((i for i,r in enumerate(rs) if r[1]&2),None);cap=next((i for i,r in enumerate(rs) if r[1]&4),None)
    enabled=[i for i,r in enumerate(rs) if 1<=r[0]<=5 and not r[1]&1]
    def hit():
        for i in range(n-1,-1,-1):
            k,f,a,b,w,h,_,_=rs[i]
            if 1<=k<=5 and a<=x<a+w and b<=y<b+h:return None if f&1 else i
        return None
    def set_focus(i):
        for k,r in enumerate(rs):r[1]=(r[1]&~2)|(2 if k==i else 0)
    def change(i,v):
        nonlocal action
        if rs[i][6]!=v:rs[i][6]=v;action=0x20000+i+1
    def activate(i):
        nonlocal action
        k=rs[i][0]
        if k==1:action=0x10000+i+1
        elif k in (2,4):change(i,1-rs[i][6])
        elif k==3 and not rs[i][6]:
            for r in rs:
                if r[0]==3 and r[7]==rs[i][7]:r[6]=0
            change(i,1)
    def slide(i):
        _,_,a,_,w,_,_,limit=rs[i]
        change(i,0 if w==1 else max(0,min(x-a,w-1))*limit//(w-1))
    if t==1 and cap is None:
        i=hit();set_focus(i)
        if i is not None:
            rs[i][1]|=4
            if rs[i][0]==5:slide(i)
    elif t==2 and cap is not None:
        rs[cap][1]&=~4
        if rs[cap][0]==5:slide(cap)
        elif cap==hit():activate(cap)
    elif t==3 and cap is not None and rs[cap][0]==5:slide(cap)
    elif t==5 and cap is not None:rs[cap][1]&=~4
    elif t==4 and cap is None:
        if x in (1,2) and enabled:
            if focus is None:i=enabled[0] if x==1 else enabled[-1]
            else:i=enabled[(enabled.index(focus)+(1 if x==1 else -1))%len(enabled)]
            set_focus(i)
        elif focus is not None:
            r=rs[focus]
            if x in (3,4) and r[0]!=5:activate(focus)
            elif r[0]==5 and x in (5,6,7,8):
                change(focus,{5:max(0,r[6]-1),6:min(r[7],r[6]+1),7:0,8:r[7]}[x])
    return rs,action
def render(rs,W,H,initial):
    px=list(initial)
    def rect(k,x,y,w,h,c):
        rad=min(w,h)//(2 if k in (3,4) else 4)
        for dy in range(h):
            for dx in range(w):
                a=max(rad-dx,dx-(w-1-rad),0);b=max(rad-dy,dy-(h-1-rad),0)
                if a*a+b*b<=rad*rad:px[(y+dy)*W+x+dx]=c
    for k,f,x,y,w,h,v,lim in rs:
        if k==0:continue
        if k==7:c=0xfffaf7
        elif k in (5,6):c=0xd0d8e2
        else:
            c=0xa075ad if v else 0xdae8f3
            if f&2:c=0xe0a0b8
            if f&4:c=0x986288
        if f&1:c=0xc8c8c8
        rect(k,x,y,w,h,c)
        if k in (5,6):
            width=w*v//lim
            if width:rect(k,x,y,width,h,0xa8a8a8 if f&1 else 0xb877aa)
        elif k in (2,3,4) and min(w,h)>=4 and (k==4 or v):
            d=min(w,h)//2;xx=x+(w-d-1 if v else 1) if k==4 else x+(w-d)//2
            rect(k,xx,y+(h-d)//2,d,d,0xeeeeee if f&1 else 0xffffff)
    return struct.pack('<'+'I'*len(px),*px)
def main():
    f=native(209,P,Q,P,P,Q);p=native(210,P,Q,P,Q,Q,Q);rng=random.Random(30209)
    def step(rs,event,alias=False):
        old=pack(rs);want,act=oracle(rs,event);ev=struct.pack('<3I',*event);n=len(rs)
        o=C.create_string_buffer(old if alias else b'Z'*len(old),len(old))
        ret=f(o if alias else old,n,ev,o if n else None,n)
        assert ret==act and o.raw==pack(want),(event,rs,ret,act,unpack(o.raw),want)
        return want
    rs=[list(r) for r in SCENE]
    seq=[(0,0,0),(1,32,32),(2,32,32),(1,32,32),(2,300,195),(1,32,80),(2,32,80),(1,122,80),(2,122,80),(1,178,80),(2,178,80),(1,125,120),(3,65535,0),(2,0,65535),(4,6,0),(4,8,0),(4,7,0),(4,1,0),(4,2,0),(1,32,32),(5,0,0),(2,32,32),(1,155,30),(2,155,30)]
    for ev in seq:rs=step(rs,ev,True)
    random_cases=0;paint_cases=0;pixels=0
    for i in range(250):
        W0=64;H0=48;rs=[]
        for k in range(rng.randrange(0,24)):
            kind=rng.randrange(8);x=rng.randrange(W0);y=rng.randrange(H0);w=rng.randrange(1,W0-x+1);h=rng.randrange(1,H0-y+1)
            aux=rng.choice([1,100,2**32-1]) if kind in (5,6) else rng.randrange(1,5) if kind==3 else 0
            value=rng.randrange(aux+1) if kind in (5,6) else rng.randrange(2) if kind in (2,4) else 0
            rs.append([kind,rng.randrange(2),x,y,w,h,value,aux])
        for j in range(240):
            typ=rng.randrange(6)
            if typ in (1,2,3):ev=(typ,rng.randrange(80),rng.randrange(60))
            elif typ==4:ev=(typ,rng.randrange(1,9),0)
            else:ev=(typ,0,0)
            rs=step(rs,ev,j%2==0);random_cases+=1
        initial=[rng.randrange(1<<32) for _ in range(W0*H0)];raw=struct.pack('<'+'I'*len(initial),*initial);can=C.create_string_buffer(b'Z'+raw+b'Z',len(raw)+2)
        assert p(C.byref(can,1),len(initial),pack(rs),len(rs),W0,H0)==len(rs)
        want=render(rs,W0,H0,initial)
        assert can.raw==b'Z'+want+b'Z',(i,rs,[(n,hex(a[0]),hex(b[0])) for n,(a,b) in enumerate(zip(struct.iter_unpack('<I',can.raw[1:-1]),struct.iter_unpack('<I',want))) if a!=b][:10])
        paint_cases+=1;pixels+=len(initial)
    # state refusal, no write. Geometry/flags/types/value/radio violations.
    raw=pack(SCENE);out=C.create_string_buffer(b'Z'*len(raw),len(raw));bad=0
    for idx,v in [(0,8),(1,8),(2,1024),(3,2**32-1),(4,0),(5,1024),(6,1),(7,1)]:
        rr=[list(r) for r in SCENE];rr[0][idx]=v
        assert f(pack(rr),len(rr),bytes(12),out,len(rr))==-22 and out.raw==b'Z'*len(raw);bad+=1
    for ev in [(6,0,0),(0,1,0),(5,0,1),(1,65536,0),(4,0,0),(4,9,0),(4,1,1)]:
        assert f(raw,len(SCENE),struct.pack('<3I',*ev),out,len(SCENE))==-22 and out.raw==b'Z'*len(raw);bad+=1
    for mutations in [[(1,1,2),(2,1,2)],[(1,1,4)],[(4,6,1),(5,6,1)],[(7,6,101)],[(7,7,0)],[(4,7,0)]]:
        rr=[list(r) for r in SCENE]
        for i,j,v in mutations:rr[i][j]=v
        assert f(pack(rr),len(rr),bytes(12),out,len(rr))==-22 and out.raw==b'Z'*len(raw);bad+=1
    for args,err in [((None,len(SCENE),bytes(12),out,len(SCENE)),-22),((raw,len(SCENE),None,out,len(SCENE)),-22),((raw,len(SCENE),bytes(12),out,1),-28),((raw,65,bytes(12),out,64),-22),((raw,len(SCENE),bytes(12),P(2**64-9),len(SCENE)),-22)]:
        assert f(*args)==err and out.raw==b'Z'*len(raw);bad+=1
    # painter refuses all before writing.
    surface=C.create_string_buffer(b'Z'*(W*HGT*4),W*HGT*4)
    for args in [(surface,W*HGT-1,raw,len(SCENE),W,HGT),(surface,W*HGT,raw,65,W,HGT),(surface,W*HGT,raw,len(SCENE),0,HGT),(surface,W*HGT,raw,len(SCENE),HGT,W),(surface,W*HGT,None,len(SCENE),W,HGT)]:
        assert p(*args)<0 and surface.raw==b'Z'*(W*HGT*4);bad+=1
    # max rows and alias event embedded in output.
    rr=[[1,0,0,0,1,1,0,0] for _ in range(64)];rr=step(rr,(1,0,0),True);assert rr[-1][1]==6
    alias=C.create_string_buffer(len(raw));C.memmove(alias,struct.pack('<3I',1,32,32),12)
    want,act=oracle(SCENE,(1,32,32));assert f(raw,len(SCENE),alias,alias,len(SCENE))==act and alias.raw==pack(want)
    assert f(raw,len(SCENE),bytes(12),None,0)==0
    # Real native linked CLI frame consumer.
    exe=H/'fixtures/widget-demo';cases=[[],seq[:3],seq[:7],seq[:13],seq[:16],seq,[(4,1,0)]*64]
    for q in cases:
        rr=SCENE
        for ev in q:rr,_=oracle(rr,ev)
        got=subprocess.run([exe],input=b''.join(struct.pack('<3I',*ev) for ev in q),capture_output=True,timeout=5)
        assert (got.returncode,got.stderr,got.stdout)==(0,b'',render(rr,W,HGT,[0xe0e8f1]*(W*HGT)))
    for b in (b'x',struct.pack('<3I',6,0,0),bytes(769)):
        got=subprocess.run([exe],input=b,capture_output=True,timeout=5);assert (got.returncode,got.stdout)==(1,b'')
    result=dict(hand_event_cases=len(seq),random_event_cases=random_cases,independent_pixel_frames=paint_cases,compared_pixels=pixels,invalid_cases=bad,maximum_alias_cases=2,query_cases=1,actual_cli_frames=len(cases),actual_cli_refusals=3)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
