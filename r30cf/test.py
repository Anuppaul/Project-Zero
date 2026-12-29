"""External native document/wrap/viewport/blit differential and refusal tests."""
import ctypes as C,mmap,struct,sys,json,random,itertools,subprocess,tarfile,tempfile,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64;U=C.c_uint32
maps=[]
def native(path,*args):
    b=path.read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def packg(g):return b"".join(struct.pack("<IiiiII",*r) for r in g)
def packs(s):return b"".join(struct.pack("<4I",*r) for r in s)
def scale(n):return (n*32+500)//1000
def wrap_ref(records,width):
    stops=[(0,0,0,0)];row=pen=0;has=False;idx=0
    for (lo,hi),it in itertools.groupby(records,key=lambda q:q[4:6]):
        g=list(it)
        if g[0][0]==0xffffffff:
            row+=1;pen=0;has=False;idx+=1;stops.append((hi,row,0,idx));continue
        adv=sum(q[1] for q in g)
        if width and has and scale(pen+adv)>width:
            row+=1;pen=0;has=False;stops.append((lo,row,0,idx))
        pen+=adv
        if scale(pen)>960:return -28
        idx+=len(g);has=True;stops.append((hi,row,scale(pen),idx))
    return stops
def hit_ref(stops,sx,sy,x,y):
    row=max(0,min(stops[-1][1],(y+sy)//64));indices=[i for i,q in enumerate(stops) if q[1]==row]
    return indices[0] if x+sx<0 else min(indices,key=lambda i:(abs(stops[i][2]-x-sx),-i))
def reveal_ref(stops,i,sx,sy,w,h):
    _,r,x,_=stops[i];y=r*64
    sx=min(max(0,max(q[2] for q in stops)+1-w),max(0,min(sx,x) if x<sx else max(sx,x-w+1)))
    sy=min(max(0,(stops[-1][1]+1)*64-h),max(0,min(sy,y) if y<sy else max(sy,y+64-h)))
    return sx,sy
def main():
    doc=native(HERE/"fixtures/147.bin",P,Q,P,Q,P,Q)
    wrap=native(HERE/"fixtures/148.bin",P,Q,Q,Q,P,Q)
    hit=native(HERE/"fixtures/149.bin",P,Q,Q,Q,S,S)
    reveal=native(HERE/"fixtures/150.bin",P,Q,Q,Q,Q,Q)
    blit=native(HERE/"fixtures/151.bin",P,Q,P,Q,P,Q)
    shape=native(ROOT/"r30cc/fixtures/139.bin",P,Q,P,Q,P,Q)
    tab=C.create_string_buffer((ROOT/"r30cc/fixtures/bengali.pzb").read_bytes());gt=C.create_string_buffer((ROOT/"r30cb/fixtures/grapheme.pzg").read_bytes())
    desc=(Q*4)(C.addressof(tab),len(tab)-1,C.addressof(gt),len(gt)-1)
    rng=random.Random(30147);counts={}
    def refdoc(t):
        out=[];off=0
        for k,part in enumerate(t.split(b"\n")):
            if k:out.append((0xffffffff,0,0,0,off,off+1));off+=1
            b=C.create_string_buffer(part);g=C.create_string_buffer(24*3072)
            n=shape(b,len(part),desc,32,g,3072)
            if n<0:return n
            out.extend((*q[:4],q[4]+off,q[5]+off) for q in struct.iter_unpack("<IiiiII",g.raw[:24*n]));off+=len(part)
        return out
    def checkdoc(t):
        b=C.create_string_buffer(t);g=C.create_string_buffer(b"Z"*(24*3072+16),24*3072+16);ref=refdoc(t)
        n=doc(b,len(t),desc,32,C.byref(g,8),3072)
        if isinstance(ref,int):assert n==ref and g.raw==b"Z"*len(g);return ref
        assert n==len(ref) and doc(b,len(t),desc,32,None,0)==n
        assert g.raw[:8]==b"Z"*8 and g.raw[8+24*n:]==b"Z"*(len(g)-8-24*n) and g.raw[8:8+24*n]==packg(ref)
        return ref
    def checkwrap(records,length,width):
        g=C.create_string_buffer(packg(records));s=C.create_string_buffer(b"Z"*(16*2049+16),16*2049+16)
        ref=wrap_ref(records,width);n=wrap(g,len(records),length,width,C.byref(s,8),2049)
        if isinstance(ref,int):assert n==ref and s.raw==b"Z"*len(s);return ref
        assert n==len(ref) and wrap(g,len(records),length,width,None,0)==n
        assert s.raw[:8]==b"Z"*8 and s.raw[8+16*n:]==b"Z"*(len(s)-8-16*n) and s.raw[8:8+16*n]==packs(ref),(width,records,ref)
        return ref
    words=["বাংলা","বাংলাদেশ","শিক্ষা","প্রগতি","স্কুল","ক্ষতি","ক্তি","প্রকৃতি","জ্ঞান","কৌ","কো","গু","রু","কঁ","কু","কী","কে","কৈ","কং","কঃ","ক্","ক্ক","ক্ট","ক্ত্র","স্ত্র","ত্র","শ্র","ক্র"," "]
    sys.path.insert(0,str(ROOT/"r30cc"));from hb_oracle import Oracle
    from font_data import FONT
    o=Oracle(FONT)
    fixed=["","\n","\n\n","বাংলা\nশিক্ষা","\nবাংলাদেশ\n\nপ্রগতি\n","\n".join(words),"বাংলা শিক্ষা\nক্ষতি জ্ঞান"," "*1024,"\n"*1024]
    for s in fixed:
        t=s.encode();g=checkdoc(t);assert isinstance(g,list)
        expected=[]
        for i,part in enumerate(s.split("\n")):
            if i:expected.append((0xffffffff,0,0,0))
            expected+=o.run(part)
        assert [q[:4] for q in g]==expected,(s,g,expected)
        for width in (0,1,32,128,320,960):checkwrap(g,len(t),width)
    counts["independent_harfbuzz_documents"]=len(fixed)
    n=0
    for _ in range(400):
        s="\n".join(" ".join(rng.choices(words,k=rng.randrange(7))) for __ in range(rng.randrange(1,7)))
        t=s.encode();g=checkdoc(t);assert isinstance(g,list),(s,g)
        for w in (0,rng.randrange(1,961)):checkwrap(g,len(t),w);n+=1
    counts["native_paragraph_cases"]=400;counts["native_document_wrap_cases"]=n+len(fixed)*6
    for raw in (b"A\n",b"\xff\n",b"\n\xe0",b"\r\n","ক্খ\n".encode()):
        assert checkdoc(raw)<0
    counts["document_profile_refusals"]=5
    hitn=revn=0
    for i in range(1400):
        g=[];off=0
        for _ in range(rng.randrange(0,75)):
            if rng.randrange(8)==0:g.append((0xffffffff,0,0,0,off,off+1));off+=1;continue
            end=off+rng.randrange(1,6)
            for __ in range(rng.randrange(1,4)):
                g.append((rng.randrange(679),rng.randrange(4097),rng.randrange(-4096,4097),rng.randrange(-4096,4097),off,end))
            off=end
        width=rng.randrange(0,961);s=checkwrap(g,off,width)
        if isinstance(s,int):continue
        b=C.create_string_buffer(packs(s))
        for j in range(16):
            x,y=rng.randrange(-1000,1500),rng.randrange(-1000,8000);sx,sy=rng.randrange(961),rng.randrange(6000)
            want=hit_ref(s,sx,sy,x,y);got=hit(b,len(s),sx,sy,x,y)
            assert got==want,(s,sx,sy,x,y,got,want);hitn+=1
            idx=rng.randrange(len(s));w,h=rng.randrange(1,1025),rng.randrange(64,1025)
            ex,ey=reveal_ref(s,idx,sx,sy,w,h);actual=reveal(b,len(s),idx,sx,sy,w|(h<<32))
            assert actual==ex|(ey<<32),(s,idx,sx,sy,w,h,actual,(ex,ey));revn+=1
    counts["synthetic_wrap_cases"]=1400;counts["viewport_hit_oracles"]=hitn;counts["caret_reveal_oracles"]=revn
    # exact maximal stops: 1024 nonempty 1-byte clusters, wrap every cluster.
    g=[(1,32,0,0,i,i+1) for i in range(1024)]
    s=checkwrap(g,1024,1);assert len(s)==2048
    b=C.create_string_buffer(packs(s));assert hit(b,len(s),0,65600,0,65536)==2046
    counts["maximum_stop_table"]=1
    # malformed glyph and stop tables, atomic capacity and overlap refusals
    out=C.create_string_buffer(b"Z"*128,128)
    good=C.create_string_buffer(packg([(1,100,0,0,0,1)]))
    invalid=[([(0,1,0,0,1,2)],2),([(0,1,0,0,0,0)],1),([(0,1,0,0,0,2)],1),([(679,0,0,0,0,1)],1),([(0,-1,0,0,0,1)],1),([(0,4097,0,0,0,1)],1),([(0,1,4097,0,0,1)],1),([(0,1,0,-4097,0,1)],1),([(0,1,0,0,0,1)]*4,1),([(0xffffffff,1,0,0,0,1)],1),([(0xffffffff,0,0,0,0,2)],2),([(0xffffffff,0,0,0,0,1),(1,0,0,0,0,1)],1)]
    for gs,n in invalid:
        a=C.create_string_buffer(packg(gs));assert wrap(a,len(gs),n,80,out,8)==-22 and out.raw==b"Z"*128
    for args,err in [((good,1,1,80,out,1),-28),((good,1,1,80,good,2),-22),((good,1,1,961,out,8),-22),((good,3073,1,80,out,8),-22),((None,1,1,80,out,8),-22),((good,1,1,80,None,8),-22)]:
        assert wrap(*args)==err and out.raw==b"Z"*128
    counts["wrap_atomic_refusals"]=len(invalid)+6
    text=C.create_string_buffer("বাংলা".encode())
    for args,err in [((text,15,desc,32,out,1),-28),((text,15,desc,32,text,1),-22),((text,1025,desc,32,out,1),-22),((text,15,None,32,out,1),-22),((text,15,desc,31,out,1),-22),((text,15,desc,32,None,1),-22)]:
        assert doc(*args)==err and out.raw==b"Z"*128
    counts["document_atomic_refusals"]=6
    badstops=[[],[(1,0,0,0)],[(0,0,1,0)],[(0,0,0,0),(0,0,2,1)],[(0,0,0,0),(1,2,0,1)],[(0,0,0,0),(1,0,961,1)],[(0,0,0,0),(1,0,1,4)],[(0,0,0,0),(2,1,0,1)],[(0,0,0,0),(0,1,0,0)],[(0,0,0,0),(1,0,1,1),(1,1,0,1),(1,2,0,1)]]
    for ss in badstops:
        b=C.create_string_buffer(packs(ss));assert hit(b,len(ss),0,0,0,0)==-22 and reveal(b,len(ss),0,0,0,64<<32|1)==-22,ss
    counts["viewport_invalid_table_refusals"]=len(badstops)*2
    n=0
    for _ in range(1800):
        dw,dh,sw,sh=[rng.randrange(1,30) for __ in range(4)]
        dst=[rng.getrandbits(32) for __ in range(dw*dh)];src=[rng.getrandbits(32) for __ in range(sw*sh)]
        dx,dy=rng.randrange(-35,35),rng.randrange(-35,35)
        x0,x1=sorted(rng.choices(range(dw+1),k=2));y0,y1=sorted(rng.choices(range(dh+1),k=2))
        d=C.create_string_buffer(struct.pack("<4I2i4I",dw,dh,sw,sh,dx,dy,x0,y0,x1,y1))
        a=(U*(dw*dh+2))(0xaaaa,*dst,0xbbbb);b=(U*(sw*sh))(*src);ref=dst.copy();copied=0
        for j in range(sh):
            for i in range(sw):
                x,y=dx+i,dy+j
                if x0<=x<x1 and y0<=y<y1:ref[y*dw+x]=src[j*sw+i];copied+=1
        assert blit(C.byref(a,4),dw*dh,b,sw*sh,d,40)==copied and list(a)==[0xaaaa,*ref,0xbbbb] and list(b)==src
        n+=1
    counts["clipped_blit_oracles"]=n
    a=(U*4)(1,2,3,4);b=(U*4)(5,6,7,8);d=C.create_string_buffer(struct.pack("<4I2i4I",2,2,2,2,0,0,0,0,2,2))
    for args in [(a,3,b,4,d,40),(a,4,b,3,d,40),(a,4,a,4,d,40),(a,4,b,4,d,39),(a,4,b,4,None,40)]:
        assert blit(*args)==-22 and list(a)==[1,2,3,4]
    for i,v in ((0,0),(1,1025),(2,0),(3,1025),(6,3),(7,3),(8,3),(9,3)):
        d2=C.create_string_buffer(d.raw[:40]);struct.pack_into("<I",d2,i*4,v);assert blit(a,4,b,4,d2,40)==-22 and list(a)==[1,2,3,4]
    counts["blit_atomic_refusals"]=13
    sys.path.insert(0,str(HERE));import demo
    query=HERE/"fixtures/multiline-query"
    for i in range(128):
        raw=("\n".join(" ".join(rng.choices(words,k=rng.randrange(7))) for _ in range(rng.randrange(1,7)))).encode()
        width=rng.randrange(1,961);w,h=rng.randrange(1,1025),rng.randrange(64,1025)
        sx,sy,x,y=rng.randrange(961),rng.randrange(6000),rng.randrange(-1000,1500),rng.randrange(-1000,8000)
        stops=wrap_ref(refdoc(raw),width);assert isinstance(stops,list)
        idx=hit_ref(stops,sx,sy,x,y);rx,ry=reveal_ref(stops,idx,sx,sy,w,h)
        p=subprocess.run([query],input=struct.pack("<5I2iI",width,w,h,sx,sy,x,y,0)+raw,capture_output=True,timeout=5)
        assert p.returncode==0 and p.stdout==struct.pack("<4I",idx,rx,ry,len(stops))+packs(stops),(i,p.returncode)
    counts["native_query_exact_cases"]=128
    valid=struct.pack("<5I2iI",80,200,128,0,0,0,0,0)
    bad=[b"",valid[:-1],valid+b"A",valid+b" "*1025,valid+b"\xff"]
    for i,v in [(0,961),(1,0),(2,63),(3,961),(4,65601),(5,65537),(6,65537),(7,1)]:
        b=bytearray(valid);struct.pack_into("<I",b,i*4,v);bad.append(b)
    for raw in bad:
        p=subprocess.run([query],input=raw,capture_output=True,timeout=5);assert p.returncode==2 and not p.stdout
    p=subprocess.run([query,"extra"],capture_output=True,timeout=5);assert p.returncode==1 and not p.stdout
    counts["native_query_refusals"]=len(bad)+1
    W,H=demo.W,demo.H;pixels=[0]*(W*H)
    def mix(a,b,t):return sum((((a>>i&255)*(256-t)+(b>>i&255)*t)>>8)<<i for i in (0,8,16,24))
    for c in demo.scene():
        _,_,x,y,w,h,rad,a,b,opacity,tex,axis=c
        for j in range(h):
            for i in range(w):
                dx=max(rad-i,i-(w-1-rad),0);dy=max(rad-j,j-(h-1-rad),0)
                if dx*dx+dy*dy>rad*rad:continue
                num,den=(i,w-1) if axis==0 else (j,h-1)
                color=a if axis==2 or not den else mix(a,b,num*256//den)
                if (i^j)&1:color=mix(color,0xffffff,tex)
                k=(y+j)*W+x+i;pixels[k]=mix(pixels[k],color,opacity)
    font=(ROOT/"r30c/fixtures/font.pzf").read_bytes();n=struct.unpack_from("<I",font,8)[0];keys=struct.unpack_from("<"+"I"*n,font,24)
    for x,y,col,line in demo.labels():
        for i,ch in enumerate(line):
            off=24+4*n+240*keys.index(ord(ch))
            for j in range(20):
                for k in range(12):
                    v=font[off+j*12+k];pos=(y+j)*W+x+i*12+k
                    pixels[pos]=mix(pixels[pos],col,v+(v>>7))
    g=refdoc(demo.TEXT.encode());expected=[]
    for i,part in enumerate(demo.TEXT.split("\n")):
        if i:expected.append((0xffffffff,0,0,0))
        expected+=o.run(part)
    assert [q[:4] for q in g]==expected
    mask=(ROOT/"r30cc/fixtures/bengali.pzm").read_bytes();SW,SH=demo.SW,demo.SH
    def signed_scale(x):return (abs(x)*32+500)//1000*(1 if x>=0 else -1)
    scroll=[]
    for vx,vy,vw,vh,width in demo.PANELS:
        stops=wrap_ref(g,width);sx,sy=reveal_ref(stops,len(stops)-1,0,0,vw-64,vh);scroll.append([sx,sy])
        for row,it in itertools.groupby(stops,key=lambda q:q[1]):
            ss=list(it);dy=vy+row*64-sy
            if dy>=vy+vh or dy+64<=vy:continue
            scratch=[0xf4edf9]*(SW*SH);pen=0
            for gid,adv,dx,dy1,_,_ in g[ss[0][3]:ss[-1][3]]:
                off,gw,gh,bx,by,n=struct.unpack_from("<IHHhhI",mask,16+gid*16)
                gx=32+signed_scale(pen+dx)+bx;gy=42-signed_scale(dy1)+by
                if n:
                    assert 0<=gx<=SW-gw and 0<=gy<=SH-gh
                    for j in range(gh):
                        for k in range(gw):
                            v=mask[off+j*gw+k];pos=(gy+j)*SW+gx+k
                            scratch[pos]=mix(scratch[pos],0x382f48,v+(v>>7))
                pen+=adv
            if row==stops[-1][1]:
                x=32+ss[-1][2]
                for j in range(8,56):scratch[j*SW+x:j*SW+x+2]=[0x7451a1]*2
            for yy in range(max(vy,dy),min(vy+vh,dy+SH)):
                lo=max(vx,vx-sx);hi=min(vx+vw,vx-sx+SW)
                start=(yy-dy)*SW+lo-vx+sx
                pixels[yy*W+lo:yy*W+hi]=scratch[start:start+hi-lo]
    p=subprocess.run([HERE/"fixtures/multiline-render"],capture_output=True,timeout=10)
    expect=struct.pack("<"+"I"*len(pixels),*pixels)
    assert p.returncode==0 and p.stdout==expect,(p.returncode,len(p.stdout),next((i for i,(a,b) in enumerate(zip(p.stdout,expect)) if a!=b),None))
    assert scroll[0][1]>0 and scroll[1][0]>0,scroll
    counts["native_scene_exact_pixels"]=W*H;counts["native_scene_scroll_xy"]=scroll
    if len(sys.argv)>2:
        from PIL import Image
        Image.frombytes("RGB",(W,H),p.stdout,"raw","BGRX").save(sys.argv[2])
    basecat=(ROOT/"r30ce/fixtures/shaped-edit.pzc").read_bytes();cat=(HERE/"fixtures/multiline.pzc").read_bytes()
    assert cat[24:24+56*52]==basecat[24:24+56*52]
    assert cat[24+56*57:24+56*57+len(basecat)-24-56*52]==basecat[24+56*52:]
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0];new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        for d,n in (("r30a","graphics-demo"),("r30b","surface-demo"),("r30c","text-editor"),("r30c","text-renderer"),("r30ca","native-editor"),("r30cb","grapheme-editor"),("r30cb","grapheme-offsets"),("r30cc","bengali-shape"),("r30cc","bengali-render"),("r30cd","bengali-visual"),("r30cd","selection-render"),("r30ce","shaped-editor")):
            rebuild((ROOT/d/"fixtures"/(n+".pzs")).read_bytes(),(ROOT/d/"fixtures"/n).read_bytes())
    counts["legacy_exact_rebuilds"]=21
    o.close();return counts
if __name__=="__main__":
    r=main();print(r,flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+"\n")
