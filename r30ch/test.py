"""Independent profile and word-layout tests; native actual CLI and pixel oracle."""
import ctypes as C,mmap,struct,sys,json,random,itertools,subprocess,tarfile,tempfile,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
from ucd_data import properties,ID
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
        if width and has and scale(pen+adv)>width:row+=1;pen=0;has=False;stops.append((lo,row,0,idx))
        pen+=adv
        if scale(pen)>960:return -28
        idx+=len(g);has=True;stops.append((hi,row,scale(pen),idx))
    return stops
def word_ref(records,width,flags):
    groups=[];idx=0
    for (lo,hi),it in itertools.groupby(records,key=lambda q:q[4:6]):
        g=list(it);groups.append((lo,hi,idx,idx+len(g),sum(q[1] for q in g),g[0][0]==0xffffffff));idx+=len(g)
    stops=[(0,0,0,0)];row=i=0
    while i<len(groups):
        if groups[i][5]:
            row+=1;stops.append((groups[i][1],row,0,groups[i][3]));i+=1;continue
        start=i;j=i;pen=0;best=None
        while j<len(groups) and not groups[j][5]:
            adv=groups[j][4]
            if width and j>start and scale(pen+adv)>width:break
            pen+=adv
            if scale(pen)>960:return -28
            j+=1
            if flags[groups[j-1][1]]==1:best=j
        if j<len(groups) and not groups[j][5] and best is not None:j=best
        pen=0
        for lo,hi,first,last,adv,hard in groups[start:j]:
            pen+=adv;stops.append((hi,row,scale(pen),last))
        i=j
        if i<len(groups) and not groups[i][5]:
            row+=1;stops.append((groups[i][0],row,0,groups[i][2]))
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
    prop=native(HERE/"fixtures/155.bin",P,Q,Q)
    br=native(HERE/"fixtures/156.bin",P,Q,P,Q,P,Q)
    wrap=native(HERE/"fixtures/157.bin",P,Q,Q,P,P,Q)
    shape=native(ROOT/"r30cf/fixtures/147.bin",P,Q,P,Q,P,Q)
    pdata=properties();rawasset=(HERE/"fixtures/line-break.pzl").read_bytes();table=C.create_string_buffer(rawasset)
    tab=C.create_string_buffer((ROOT/"r30cc/fixtures/bengali.pzb").read_bytes());gt=C.create_string_buffer((ROOT/"r30cb/fixtures/grapheme.pzg").read_bytes());desc=(Q*4)(C.addressof(tab),len(tab)-1,C.addressof(gt),len(gt)-1)
    rng=random.Random(30157);counts={}
    n=0
    for cp in range(0x110000):
        if 0xd800<=cp<=0xdfff:assert prop(table,len(rawasset),cp)==-22
        else:assert prop(table,len(rawasset),cp)==pdata[cp];n+=1
    counts["unicode_scalar_property_matches"]=n;counts["surrogate_refusals"]=2048
    for args in ((table,len(rawasset),0x110000),(table,len(rawasset)-1,0),(None,len(rawasset),0)):
        assert prop(*args)==-22
    for off in (0,8,12,16):
        b=C.create_string_buffer(rawasset);b[off]=bytes([b.raw[off]^1]);assert prop(b,len(rawasset),0)==-22
    counts["property_specific_refusals"]=7
    def checkmap(raw,want=None):
        t=C.create_string_buffer(raw);out=C.create_string_buffer(b"Z"*(len(raw)+3),len(raw)+3)
        r=br(t,len(raw),table,len(rawasset),C.byref(out,1),len(raw)+1)
        if want is None:assert r<0 and out.raw==b"Z"*len(out),(raw,r);return
        assert r==len(want) and out.raw==b"Z"+want+b"Z" and br(t,len(raw),table,len(rawasset),None,0)==r,(raw,r,out.raw,want)
        return want
    passed=excluded=0
    for l in (HERE/"ucd/line-break-test.txt").read_text().splitlines():
        if l.startswith("#"):continue
        t=l.split();cp=[int(x,16) for x in t[1::2]];raw="".join(map(chr,cp)).encode("utf8","surrogatepass")
        if any(pdata[c]&63>16 or 0xd800<=c<=0xdfff for c in cp):checkmap(raw);excluded+=1;continue
        flags=bytearray(len(raw)+1);off=0
        for i,c in enumerate(cp):
            if t[i*2]=="÷":flags[off]=2 if i and 10<=pdata[cp[i-1]]&63<=13 else 1
            off+=len(chr(c).encode())
        flags[-1]=2;checkmap(raw,bytes(flags));passed+=1
    counts["official_profile_vectors_passed"]=passed;counts["official_out_of_profile_vectors_refused"]=excluded
    assert (passed,excluded)==(1192,9082)
    def refmap(s):
        raw=s.encode();f=bytearray(len(raw)+1);offset=0;previous=None;effective=None;ep=False;ri=0;zw=False
        for c in s:
            val=pdata[ord(c)];cl=val&63;assert cl<=16
            attach=cl in (4,5) and previous is not None and previous not in (6,7,10,11,12,13)
            eff=effective if attach else 0 if cl in (4,5) else cl
            next_ep=ep if attach else bool(val&64)
            if previous is None or previous==11 and cl==12:flag=0
            elif previous in (10,11,12,13):flag=2
            elif cl in (6,7,10,11,12,13):flag=0
            elif zw:flag=1
            elif previous==5 or attach:flag=0
            elif effective==8 or eff==8 or effective==9 or eff==9 and effective!=6:flag=0
            elif effective==6:flag=1
            elif effective in (0,1,2) and eff in (0,1,2):flag=0
            elif effective==14 and eff==14 and ri%2:flag=0
            elif eff==16 and (effective==15 or ep):flag=0
            else:flag=1
            f[offset]=flag;offset+=len(c.encode());previous=cl;effective=eff;ep=next_ep
            if not attach:ri=ri+1 if eff==14 else 0
            zw=cl==7 or cl==6 and zw
        f[-1]=2;return bytes(f)
    chars=["a","ক","ি","্","א","0","০","本"," ","\r","\n","\v","\u0085","\u200b","\u200d","\u2060","\u00a0","\U0001f1e6","\u261d","\U0001f3fb","\U0001f02c","\u0308"]
    for _ in range(4000):
        s="".join(rng.choices(chars,k=rng.randrange(0,70)));checkmap(s.encode(),refmap(s))
    counts["random_profile_maps"]=4000
    for s in ("","a"*1024,"\n"*1024," "*1024):checkmap(s.encode(),refmap(s))
    counts["map_capacity_cases"]=4
    # All refusals remain atomic (including malformed, non-profile, spans).
    for raw in (b"\xff",b"\xc0\x80",b"\xe0\x80\x80",b"\xed\xa0\x80",b"\xf4\x90\x80\x80",b"\xe0",b"a!",b" "*1025):
        if len(raw)>1024:
            t=C.create_string_buffer(raw);out=C.create_string_buffer(b"Z"*1025,1025);assert br(t,len(raw),table,len(rawasset),out,1025)==-22 and out.raw==b"Z"*1025
        else:checkmap(raw)
    t=C.create_string_buffer(b"abc");out=C.create_string_buffer(b"Z"*8,8)
    for args,err in [((t,3,table,len(rawasset),out,3),-28),((t,3,table,len(rawasset),t,4),-22),((t,3,table,len(rawasset)-1,out,8),-22),((t,3,None,len(rawasset),out,8),-22),((t,3,table,len(rawasset),None,8),-22),((t,3,table,len(rawasset),out,0),-22)]:
        assert br(*args)==err and out.raw==b"Z"*8
    counts["map_specific_refusals"]=14
    def refdoc(raw):
        t=C.create_string_buffer(raw);buf=C.create_string_buffer(24*3072);n=shape(t,len(raw),desc,32,buf,3072);assert n>=0
        return list(struct.iter_unpack("<IiiiII",buf.raw[:24*n]))
    def checkwrap(g,flags,w):
        raw=packg(g);buf=C.create_string_buffer(raw);f=C.create_string_buffer(flags);d=C.create_string_buffer(struct.pack("<QII",C.addressof(f),w,len(flags)));out=C.create_string_buffer(b"Z"*(16*2049+2),16*2049+2)
        want=word_ref(g,w,flags);n=wrap(buf,len(g),len(flags)-1,d,C.byref(out,1),2049)
        if isinstance(want,int):assert n==want and out.raw==b"Z"*len(out);return want
        assert n==len(want) and out.raw==b"Z"+packs(want)+b"Z"*(len(out)-1-n*16),(w,n,want,g,flags)
        assert wrap(buf,len(g),len(flags)-1,d,None,0)==n
        return want
    for _ in range(1800):
        g=[];flags=bytearray([0]);off=0
        for __ in range(rng.randrange(0,100)):
            if rng.randrange(9)==0:g.append((0xffffffff,0,0,0,off,off+1));off+=1;flags.append(2);continue
            end=off+rng.randrange(1,5)
            for ___ in range(rng.randrange(1,4)):g.append((rng.randrange(679),rng.randrange(4097),rng.randrange(-4096,4097),rng.randrange(-4096,4097),off,end))
            flags+=bytes(rng.randrange(2) for _ in range(end-off));off=end
        flags[-1]=2;checkwrap(g,bytes(flags),rng.randrange(0,961))
    counts["synthetic_word_layouts"]=1800
    words=["বাংলাদেশ","শিক্ষা","প্রগতি","স্কুল","জ্ঞান","ক্ষতি","প্রকৃতি","কা","কি","কী","কু","কূ","কৃ","কে","কৈ","কো","কৌ","বাংলা"]
    changed=0
    for _ in range(500):
        s="\n".join(" ".join(rng.choices(words,k=rng.randrange(8))) for __ in range(rng.randrange(1,6)))
        raw=s.encode();g=refdoc(raw);flags=refmap(s);w=rng.randrange(1,961);got=checkwrap(g,flags,w)
        if got!=wrap_ref(g,w):changed+=1
    assert changed>0;counts["shaped_word_layouts"]=500;counts["distinct_from_cluster_wrap"]=changed
    g=[(1,32,0,0,i,i+1) for i in range(1024)];assert len(checkwrap(g,bytes([0]*1024+[2]),1))==2048
    counts["maximum_stop_table"]=1
    # Invalid map descriptor and mandatory consistency; destination unchanged.
    g=C.create_string_buffer(packg([(1,100,0,0,0,1),(1,100,0,0,1,2)]));flags=C.create_string_buffer(b"\0\1\2");d=C.create_string_buffer(struct.pack("<QII",C.addressof(flags),100,3));out=C.create_string_buffer(b"Z"*128,128)
    for flagsraw in (b"\1\1\2",b"\0\3\2",b"\0\1\1",b"\0\2\2"):
        f=C.create_string_buffer(flagsraw);dd=C.create_string_buffer(struct.pack("<QII",C.addressof(f),100,3));assert wrap(g,2,2,dd,out,8)==-22 and out.raw==b"Z"*128
    for args,err in [((g,2,2,d,out,1),-28),((g,2,2,d,g,3),-22),((g,2,2,d,d,3),-22),((g,2,2,d,flags,3),-22),((g,2,2,None,out,8),-22)]:
        assert wrap(*args)==err and out.raw==b"Z"*128
    hard=C.create_string_buffer(packg([(0xffffffff,0,0,0,0,1),(1,100,0,0,1,2)]))
    assert wrap(hard,2,2,d,out,8)==-22 and out.raw==b"Z"*128
    counts["wrap_specific_refusals"]=10
    # Actual native SDK executable and independent geometry.
    query=HERE/"fixtures/word-query"
    for _ in range(128):
        s="\n".join(" ".join(rng.choices(words,k=rng.randrange(7))) for __ in range(rng.randrange(1,5)))
        raw=s.encode();width=rng.randrange(1,961);w,h=rng.randrange(1,1025),rng.randrange(64,1025)
        sx,sy,x,y=rng.randrange(961),rng.randrange(6000),rng.randrange(-1000,1500),rng.randrange(-1000,8000)
        stops=word_ref(refdoc(raw),width,refmap(s));idx=hit_ref(stops,sx,sy,x,y);rx,ry=reveal_ref(stops,idx,sx,sy,w,h)
        p=subprocess.run([query],input=struct.pack("<5I2iI",width,w,h,sx,sy,x,y,0)+raw,capture_output=True,timeout=5)
        assert p.returncode==0 and p.stdout==struct.pack("<4I",idx,rx,ry,len(stops))+packs(stops)
    counts["actual_native_queries"]=128
    valid=struct.pack("<5I2iI",80,200,128,0,0,0,0,0)
    bad=[b"",valid[:-1],valid+b"A",valid+b" "*1025,valid+b"\xff"]
    for i,v in [(0,961),(1,0),(2,63),(3,961),(4,65601),(5,65537),(6,65537),(7,1)]:
        b=bytearray(valid);struct.pack_into("<I",b,i*4,v);bad.append(b)
    for raw in bad:
        p=subprocess.run([query],input=raw,capture_output=True,timeout=5);assert p.returncode==2 and not p.stdout
    p=subprocess.run([query,"extra"],capture_output=True,timeout=5);assert p.returncode==1 and not p.stdout
    counts["native_query_refusals"]=len(bad)+1
    sys.path.insert(0,str(HERE));import demo
    sys.path.insert(0,str(ROOT/"r30cc"));from hb_oracle import Oracle
    from font_data import FONT
    o=Oracle(FONT)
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
    for i,(vx,vy,vw,vh,width) in enumerate(demo.PANELS):
        stops=word_ref(g,width,refmap(demo.TEXT)) if i else wrap_ref(g,width);sx,sy=reveal_ref(stops,len(stops)-1,0,0,vw-64,vh);scroll.append([sx,sy])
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
    p=subprocess.run([HERE/"fixtures/word-render"],capture_output=True,timeout=10)
    expect=struct.pack("<"+"I"*len(pixels),*pixels)
    assert p.returncode==0 and p.stdout==expect,(p.returncode,len(p.stdout),next((i for i,(a,b) in enumerate(zip(p.stdout,expect)) if a!=b),None))
    assert word_ref(g,demo.PANELS[1][-1],refmap(demo.TEXT))!=wrap_ref(g,demo.PANELS[0][-1])
    counts["native_scene_exact_pixels"]=W*H;counts["native_scene_scroll_xy"]=scroll
    if len(sys.argv)>2:
        from PIL import Image
        Image.frombytes("RGB",(W,H),p.stdout,"raw","BGRX").save(sys.argv[2])
    basecat=(ROOT/"r30cg/fixtures/multiline-edit.pzc").read_bytes();cat=(HERE/"fixtures/word-layout.pzc").read_bytes()
    assert cat[24:24+56*59]==basecat[24:24+56*59]
    assert cat[24+56*63:24+56*63+len(basecat)-24-56*59]==basecat[24+56*59:]
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0];new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        for d,n in (("r30a","graphics-demo"),("r30b","surface-demo"),("r30c","text-editor"),("r30c","text-renderer"),("r30ca","native-editor"),("r30cb","grapheme-editor"),("r30cb","grapheme-offsets"),("r30cc","bengali-shape"),("r30cc","bengali-render"),("r30cd","bengali-visual"),("r30cd","selection-render"),("r30ce","shaped-editor"),("r30cf","multiline-query"),("r30cf","multiline-render"),("r30cg","multiline-editor")):
            rebuild((ROOT/d/"fixtures"/(n+".pzs")).read_bytes(),(ROOT/d/"fixtures"/n).read_bytes())
    counts["legacy_exact_rebuilds"]=24
    o.close();return counts
if __name__=="__main__":
    r=main();print(r,flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+"\n")
