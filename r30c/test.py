"""External exact Unicode, editing and raster oracle."""
import ctypes as C,mmap,random,json,sys,struct,subprocess,tarfile,tempfile,hashlib
from pathlib import Path
from build import ROOT
HERE=Path(__file__).resolve().parent
P=C.c_void_p;Q=C.c_uint64;U=C.c_uint32;S=C.c_int64
maps=[]
def native(i,*args):
    b=(HERE/"fixtures"/f"{i}.bin").read_bytes();m=mmap.mmap(-1,len(b),prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));assert C.CDLL(None).mprotect(P(p),C.c_size_t(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def getbuf(b):return C.create_string_buffer(b,max(1,len(b)))
class Insert(C.Structure):_fields_=[("ptr",P),("length",Q)]
class Glyph(C.Structure):_fields_=[("W",U),("H",U),("x",U),("y",U),("w",U),("h",U),("color",U),("opacity",U),("mask",P),("length",Q)]
def mix(a,b,t):return sum((((a>>i&255)*(256-t)+(b>>i&255)*t)>>8)<<i for i in (0,8,16))
def main():
    rng=random.Random(303);rows={}
    dec=native(123,P,Q);idx=native(124,P,Q,Q);edit=native(125,P,Q,Q,Q,Q,P);copy=native(126,P,Q,Q,Q,P,Q);glyph=native(127,P,Q,P);lookup=native(128,P,Q,U)
    # Every Unicode scalar, and every surrogate as malformed UTF-8.
    for scalar in range(0x110000):
        raw=chr(scalar).encode("utf-8","surrogatepass");b=getbuf(raw)
        expected=-84 if 0xd800<=scalar<=0xdfff else (len(raw)<<32)|scalar
        assert dec(b,len(raw))==expected,(scalar,dec(b,len(raw)),expected)
    for i in range(12000):
        raw=rng.randbytes(rng.randrange(1,9));b=getbuf(raw)
        try:s=raw.decode("utf-8");e=(len(s[0].encode())<<32)|ord(s[0])
        except UnicodeDecodeError:
            # Valid first scalar is allowed even if later bytes malformed.
            e=-84
            for n in range(1,min(4,len(raw))+1):
                try:
                    ch=raw[:n].decode()
                    if len(ch)==1:e=(n<<32)|ord(ch);break
                except UnicodeDecodeError:pass
        assert dec(b,len(raw))==e,(raw,e,dec(b,len(raw)))
    for bad,n,e in ((None,0,0),(None,1,-22),(None,65537,-22)):
        assert dec(bad,n)==e
    rows["utf8_next"]=0x110000+12003
    pool=["A","é","Ω","Ж","বাংলা","中","😀","\x00","\u0301","\u200d"]
    for i in range(2200):
        s="".join(rng.choices(pool,k=rng.randrange(18)));raw=s.encode();b=getbuf(raw);n=rng.randrange(len(s)+2)
        assert idx(b,len(raw),n)==(len(s[:n].encode()) if n<=len(s) else -34)
        raw+=b"\xff";b=getbuf(raw);assert idx(b,len(raw),n)==-84
    assert idx(None,0,0)==0 and idx(None,0,1)==-34 and idx(None,1,0)==-22
    rows["utf8_boundary"]=4403
    for i in range(2400):
        s="".join(rng.choices(pool,k=rng.randrange(15)));ins="".join(rng.choices(pool,k=rng.randrange(8)));raw=s.encode();insert=ins.encode()
        start=rng.randrange(len(s)+1);end=rng.randrange(start,len(s)+1);ex=(s[:start]+ins+s[end:]).encode()
        cap=max(len(raw),len(ex))+rng.randrange(5);cap=max(cap,1)
        b=(C.c_ubyte*(cap+2))(0xaa,*raw,*([0xcc]*(cap-len(raw))),0xbb)
        ib=getbuf(insert);desc=Insert(C.addressof(ib),len(insert))
        n=edit(C.byref(b,1),cap,len(raw),start,end,C.byref(desc))
        assert n==len(ex) and bytes(b)[1:1+n]==ex and b[0]==0xaa and b[-1]==0xbb,(s,ins,start,end,n)
    # errors preserve bytes, including invalid suffix, invalid insert, overflow, alias, order.
    for raw,ins,st,en,cap,expected in [(b"a\xff",b"x",0,1,8,-84),(b"abc",b"\xff",0,1,8,-84),(b"abc",b"long",0,0,3,-28),(b"abc",b"x",4,4,8,-34),(b"abc",b"x",2,1,8,-34)]:
        b=getbuf(raw+b"\x00"*(cap-len(raw)));ib=getbuf(ins);d=Insert(C.addressof(ib),len(ins));before=b.raw
        assert edit(b,cap,len(raw),st,en,C.byref(d))==expected and b.raw==before
    b=getbuf(b"abc.....");d=Insert(C.addressof(b)+1,1);assert edit(b,8,3,0,1,C.byref(d))==-22 and b.raw==b"abc....."
    rows["text_replace"]=2406
    for i in range(2400):
        s="".join(rng.choices(pool,k=rng.randrange(16)));raw=s.encode();st=rng.randrange(len(s)+1);en=rng.randrange(st,len(s)+1);ex=s[st:en].encode()
        b=getbuf(raw);cap=max(1,len(ex));out=(C.c_ubyte*(cap+2))(*([0xcc]*(cap+2)))
        n=copy(b,len(raw),st,en,C.byref(out,1),cap);assert n==len(ex) and bytes(out)[1:1+n]==ex and out[0]==out[-1]==0xcc
    raw=getbuf(b"abc\xff");out=getbuf(b"....");assert copy(raw,4,0,1,out,4)==-84 and out.raw==b"...."
    raw=getbuf(b"abc");assert copy(raw,3,0,3,out,2)==-28 and out.raw==b"...."
    assert copy(raw,3,2,1,out,4)==-34
    b=getbuf(b"abcdef");assert copy(b,6,0,4,C.byref(b,2),4)==4 and b.raw==b"ababcd"
    rows["selection_copy"]=2404
    for i in range(1600):
        W,H=rng.randrange(1,35),rng.randrange(1,35);x,y=rng.randrange(W),rng.randrange(H);w,h=rng.randrange(1,W-x+1),rng.randrange(1,H-y+1);c=rng.randrange(1<<24);opacity=rng.randrange(257)
        raw=rng.randbytes(w*h);mask=getbuf(raw);b=[rng.randrange(1<<24) for _ in range(W*H)]
        dst=(U*(W*H+2))(0xdeadbeef,*b,0xcafebabe);d=Glyph(W,H,x,y,w,h,c,opacity,C.addressof(mask),len(raw))
        assert glyph(C.byref(dst,4),W*H,C.byref(d))==0
        for j in range(h):
            for k in range(w):
                v=raw[j*w+k];t=((v+(v>>7))*opacity)>>8;ix=(y+j)*W+x+k;b[ix]=mix(b[ix],c,t)
        assert list(dst)==[0xdeadbeef,*b,0xcafebabe]
    mask=getbuf(b"\xff"*4);dest=(U*16)(*([1]*16))
    for fields in ((4,4,3,0,2,2,0x123456,256,C.addressof(mask),4),(4,4,0,0,2,2,0xffffffff,256,C.addressof(mask),4),(4,4,0,0,2,2,0,257,C.addressof(mask),4),(4,4,0,0,2,2,0,256,C.addressof(dest),4),(4,4,0,0,2,2,0,256,C.addressof(mask),3)):
        assert glyph(dest,16,C.byref(Glyph(*fields)))==-22 and list(dest)==[1]*16
    rows["glyph_mask"]=1605
    for i in range(2000):
        keys=sorted(set(rng.randrange(0xd800) for _ in range(rng.randrange(200))));b=(U*len(keys))(*keys)
        n=rng.choice(keys) if keys and rng.randrange(2) else rng.randrange(0xd800)
        assert lookup(b,len(keys),n)==(keys.index(n) if n in keys else -2)
    assert lookup(None,1,0)==-22 and lookup(None,0,0)==-2 and lookup((U*1)(1),1,0xd800)==-22
    rows["font_lookup"]=2003
    measure=native(129,P,Q,U)
    for i in range(2000):
        s="".join(rng.choices(pool,k=rng.randrange(30)));raw=s.encode();a=rng.randrange(1025)
        assert measure(getbuf(raw),len(raw),a)==len(s)*a
        assert measure(getbuf(raw+b"\xff"),len(raw)+1,a)==-84
    for ptr,n,a,e in ((None,0,0,0),(None,1,1,-22),(None,0,1025,-22),(None,65537,1,-22),(getbuf(b"a"*65536),65536,1024,67108864)):
        assert measure(ptr,n,a)==e
    rows["text_measure"]=4005
    root=HERE/"fixtures"
    for i in range(200):
        s="".join(rng.choices(pool,k=rng.randrange(100)));t="".join(rng.choices(pool,k=rng.randrange(30)))
        a,b=rng.randrange(len(s)+1),rng.randrange(len(s)+1);a,b=sorted((a,b))
        raw=s.encode();insert=t.encode();new=(s[:a]+t+s[b:]);clip=s[a:b].encode()
        wire=struct.pack("<4I",len(raw),a,b,len(insert))+raw+insert
        p=subprocess.run([root/"text-editor"],input=wire,capture_output=True,timeout=3)
        assert p.returncode==0 and p.stdout==struct.pack("<3I",len(new.encode()),len(clip),len(new)*12)+new.encode()+clip
    for wire in (b"",b"invalid",struct.pack("<4I",1,0,0,0)+b"\xff",struct.pack("<4I",1,2,2,0)+b"a",struct.pack("<4I",1,1,0,0)+b"a",struct.pack("<4I",0,0,0,1)+b"\xff",struct.pack("<4I",0,0,0,0)+b"x",struct.pack("<4I",1025,0,0,0)+b"a"*1025):
        p=subprocess.run([root/"text-editor"],input=wire,capture_output=True,timeout=3);assert p.returncode==2 and not p.stdout
    p=subprocess.run([root/"text-editor","extra"],capture_output=True,timeout=3);assert p.returncode==1 and not p.stdout
    rows["native_editor"]=209
    from demo import scene,W,H
    font=(root/"font.pzf").read_bytes();count,fw,fh,adv=struct.unpack_from("<4I",font,8)
    keys=struct.unpack_from("<"+"I"*count,font,24)
    assert keys==tuple(sorted(set(keys))) and 0xfffd in keys and len(font)==24+count*(4+fw*fh)
    masks={k:font[24+4*count+i*fw*fh:24+4*count+(i+1)*fw*fh] for i,k in enumerate(keys)}
    rects,texts=scene();canvas=[0]*(W*H)
    for _,_,x,y,w,h,r,a,b,o,tex,axis in rects:
        for j in range(h):
            for i in range(w):
                dx=max(r-i,i-(w-1-r),0);dy=max(r-j,j-(h-1-r),0)
                if dx*dx+dy*dy>r*r:continue
                n,d=(i,w-1) if axis==0 else (j,h-1)
                color=a if axis==2 or not d else mix(a,b,n*256//d)
                if (i^j)&1:color=mix(color,0xffffff,tex)
                k=(y+j)*W+x+i;canvas[k]=mix(canvas[k],color,o)
    for x,y,color,t in texts:
        for scalar in map(ord,t):
            m=masks.get(scalar,masks[0xfffd])
            for j in range(fh):
                for i in range(fw):
                    v=m[j*fw+i];k=(y+j)*W+x+i
                    canvas[k]=mix(canvas[k],color,v+(v>>7))
            x+=adv
    p=subprocess.run([root/"text-renderer"],capture_output=True,timeout=3)
    assert p.returncode==0 and p.stdout==struct.pack("<"+"I"*len(canvas),*canvas)
    p=subprocess.run([root/"text-renderer","extra"],capture_output=True,timeout=3);assert p.returncode==1 and not p.stdout
    rows["native_renderer"]=3
    base=(ROOT/"r30b/fixtures/surface.pzc").read_bytes();cat=(root/"text.pzc").read_bytes()
    assert cat[24:24+56*28]==base[24:24+56*28]
    assert cat[24+56*36:24+56*36+len(base)-24-56*28]==base[24+56*28:]
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0]
            new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        for d,n in (("r30a","graphics-demo"),("r30b","surface-demo")):
            rebuild((ROOT/d/"fixtures"/(n+".pzs")).read_bytes(),(ROOT/d/"fixtures"/n).read_bytes())
    rows["legacy_exact_rebuilds"]=11
    return rows
if __name__=="__main__":
    r=main();print(r,flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+"\n")
