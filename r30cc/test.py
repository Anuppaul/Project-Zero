"""Native RX tests; exact table rules, independent HarfBuzz and pixel oracles."""
import ctypes as C,mmap,random,json,struct,sys,subprocess,tarfile,tempfile,hashlib
from pathlib import Path
from font_data import Font,FONT,SUFFIXES,suffix_id,base_key
from hb_oracle import Oracle
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
P=C.c_void_p;Q=C.c_uint64;U=C.c_uint32;S=C.c_int64
maps=[]
def native(i,*args):
    b=(HERE/"fixtures"/f"{i}.bin").read_bytes();m=mmap.mmap(-1,len(b),prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));assert C.CDLL(None).mprotect(P(p),C.c_size_t(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def tables():
    b=(HERE/"fixtures/bengali.pzb").read_bytes();_,n,r=struct.unpack_from("<8sII",b)
    bases=dict(struct.iter_unpack("<II",b[16:16+n*8]));recipes={}
    for i in range(r):
        p=16+n*8+i*32;k,c,z=struct.unpack_from("<IHH",b,p);assert z==0 and 1<=c<=3
        recipes[k]=list(struct.iter_unpack("<Hhhh",b[p+8:p+8+c*8]))
    return b,bases,recipes
def base_text(key):
    n=key>>24
    if n==1 and key&0xff>=128:return {128:" ",129:"।",130:"॥"}[key&255]
    return "্".join(chr(0x980+((key>>(7*i))&127)) for i in range(n))
def main():
    f=Font();o=Oracle(FONT);data,bases,recipes=tables();tab=C.create_string_buffer(data)
    gg=(ROOT/"r30cb/fixtures/grapheme.pzg").read_bytes();gt=C.create_string_buffer(gg)
    nunit=native(138,P,Q,P,U,P,Q);nrun=native(139,P,Q,P,Q,P,Q)
    class Desc(C.Structure):_fields_=[("shape",P),("shape_len",Q),("grapheme",P),("grapheme_len",Q)]
    desc=Desc(C.addressof(tab),len(data),C.addressof(gt),len(gg));rows={}
    def unit(s,initial=1):
        raw=s.encode();buf=C.create_string_buffer(raw)
        out=(C.c_ubyte*64)(*([0xa5]*64));n=nunit(buf,len(raw),tab,initial,C.byref(out,8),3)
        assert bytes(out)[:8]==bytes([0xa5])*8 and bytes(out)[56:]==bytes([0xa5])*8
        if n<0:assert bytes(out)==bytes([0xa5])*64;return n
        assert nunit(buf,len(raw),tab,initial,None,0)==n
        return list(struct.iter_unpack("<Iiii",bytes(out)[8:8+16*n]))
    count=0;refusals=0
    for k,g in bases.items():
        base=base_text(k);assert base_key(base)==k
        for suf in SUFFIXES:
            for init in (0,1):
                key=(g<<8)|(suffix_id(suf)<<1)|init
                actual=unit(base+suf,init);expected=recipes.get(key,-95)
                # grammar can reject unsupported suffixes on special bases, otherwise exact recipe.
                assert actual==expected,(base,suf,init,actual,expected)
                if isinstance(expected,list):
                    hb=o.run(base+suf if init else "ক"+base+suf)
                    if not init:assert hb.pop(0)==(f.ids["kabeng"],f.metrics["kabeng"][0],0,0)
                    assert actual==hb,(base,suf,init,actual,hb);count+=1
                else:refusals+=1
    rows["qualified_native_units_hb_exact"]=count;rows["unsupported_units_refused"]=refusals
    for raw in (b"\xff",b"a\xff",b"\xe0\xa6",b"\xed\xa0\x80"):
        b=C.create_string_buffer(raw);out=C.create_string_buffer(b"X"*48,48)
        assert nunit(b,len(raw),tab,1,out,3)==-84 and out.raw==b"X"*48
    for s in ("A","😀","র্"+"ক","ক্"+"খ","ক"+"\u09ff","ক"+"া"+"া"):
        assert unit(s)==-95,(s,unit(s))
    rows["malformed_and_out_of_profile_units"]=10
    def run(s):
        raw=s.encode();b=C.create_string_buffer(raw);out=(C.c_ubyte*(24*3072+16))(*([0xa5]*(24*3072+16)))
        n=nrun(b,len(raw),C.byref(desc),32,C.byref(out,8),3072)
        assert bytes(out)[:8]==b"\xa5"*8 and bytes(out)[-8:]==b"\xa5"*8
        if n<0:assert bytes(out)==b"\xa5"*len(out);return n
        assert nrun(b,len(raw),C.byref(desc),32,None,0)==n
        return list(struct.iter_unpack("<IiiiII",bytes(out)[8:8+24*n]))
    words=["বাংলা","বাংলাদেশ","শিক্ষা","প্রগতি","স্কুল","ক্ষতি","ক্তি","প্রকৃতি","জ্ঞান","কৌ","কো","গু","রু","কঁ","কু","কী","কে","কৈ","কং","কঃ","ক্","ক্ক","ক্ট","ক্ত্র","স্ত্র","ত্র","শ্র","ক্র"]
    for s in words:
        r=run(s);assert isinstance(r,list),(s,r)
        assert [x[:4] for x in r]==o.run(s),(s,r,o.run(s))
        for x in r:assert 0<=x[4]<x[5]<=len(s.encode())
    rows["whole_word_hb_exact"]=len(words)
    for s in ("বাংলা শিক্ষা","বাংলাদেশ প্রগতি","ক্ষতি জ্ঞান","কা কি কী কু কূ কৃ কে কৈ কো কৌ",""):
        r=run(s);assert isinstance(r,list),(s,r)
        assert [x[:4] for x in r]==o.run(s),(s,r,o.run(s))
    rows["whole_run_hb_exact"]=5
    for s in ("বাংলা A","ক্"+"খ","😀","ক"+"া"+"া"):
        assert run(s)==-95
    raw="বাংলা".encode();b=C.create_string_buffer(raw);out=C.create_string_buffer(b"x"*24,24)
    assert nrun(b,len(raw),C.byref(desc),32,out,1)==-28 and out.raw==b"x"*24
    rows["run_refusals"]=5
    ras=native(141,P,Q,P,Q,P,Q);mask=(HERE/"fixtures/bengali.pzm").read_bytes();atlas=C.create_string_buffer(mask)
    class RasterDesc(C.Structure):_fields_=[("w",U),("h",U),("x",U),("y",U),("color",U),("opacity",U),("atlas",P),("length",Q),("reserved",Q)]
    def scale(x):return (abs(x)*32+500)//1000*(1 if x>=0 else -1)
    def oracle_pixel(p,w,h,x,y,color,opacity,records):
        pen=0
        for gid,adv,dx,dy,_,_ in records:
            off,gw,gh,bx,by,n=struct.unpack_from("<IHHhhI",mask,16+gid*16)
            gx=x+scale(pen+dx)+bx;gy=y-scale(dy)+by
            if n:
                assert 0<=gx<=w-gw and 0<=gy<=h-gh
                for j in range(gh):
                    for i in range(gw):
                        v=mask[off+j*gw+i];t=((v+(v>>7))*opacity)>>8;k=(gy+j)*w+gx+i
                        p[k]=sum((((p[k]>>sh&255)*(256-t)+(color>>sh&255)*t)>>8)<<sh for sh in (0,8,16))
            pen+=adv
        return pen
    rng=random.Random(30141)
    for i in range(300):
        s=rng.choice(words);r=run(s);assert isinstance(r,list)
        raw=b"".join(struct.pack("<IiiiII",*q) for q in r);rr=C.create_string_buffer(raw)
        w,h=384,64;x,y=rng.randrange(10,26),rng.randrange(36,44);color=rng.randrange(1<<24);opacity=rng.randrange(257)
        bg=rng.randrange(1<<24);p=[bg]*(w*h);canvas=(U*(w*h+2))(0xaa,*p,0xbb)
        d=RasterDesc(w,h,x,y,color,opacity,C.addressof(atlas),len(mask),0)
        expected=oracle_pixel(p,w,h,x,y,color,opacity,r)
        assert ras(C.byref(canvas,4),w*h,C.byref(d),48,rr,len(r))==expected,(s,expected)
        assert list(canvas)==[0xaa,*p,0xbb],s
    rows["native_variable_raster_oracle"]=300
    r=run("বাংলা");rr=C.create_string_buffer(b"".join(struct.pack("<IiiiII",*q) for q in r));w,h=384,64
    canvas=(U*(w*h))(*([0x123456]* (w*h)));before=bytes(canvas)
    for d,e in [(RasterDesc(w,h,w-1,40,0,256,C.addressof(atlas),len(mask),0),-28),
                (RasterDesc(w,h,20,0,0,256,C.addressof(atlas),len(mask),0),-28),
                (RasterDesc(w,h,20,40,0,257,C.addressof(atlas),len(mask),0),-22),
                (RasterDesc(w,h,20,40,0,256,C.addressof(atlas),len(mask)-1,0),-22)]:
        assert ras(canvas,w*h,C.byref(d),48,rr,len(r))==e and bytes(canvas)==before
    rows["raster_refusals"]=4
    from demo import scene,W,H
    exe=HERE/"fixtures/bengali-shape"
    n=0
    for s in words+["বাংলা শিক্ষা","বাংলাদেশ প্রগতি","ক্ষতি জ্ঞান","কা কি কী কু কূ কৃ কে কৈ কো কৌ",""," "*1024]:
        r=run(s);assert isinstance(r,list)
        p=subprocess.run([exe],input=s.encode(),capture_output=True,timeout=5)
        assert p.returncode==0 and list(struct.iter_unpack("<IiiiII",p.stdout))==r,(s,p.returncode);n+=1
    for raw in (b"\xff",b" "*1025,"ক্খ".encode(),"বাংলা A".encode()):
        p=subprocess.run([exe],input=raw,capture_output=True,timeout=5);assert p.returncode==2 and not p.stdout;n+=1
    p=subprocess.run([exe,"extra"],capture_output=True,timeout=5);assert p.returncode==1 and not p.stdout;n+=1
    rows["native_shape_cli"]=n
    rects,lines=scene();p=[0]*(W*H)
    def mix(a,b,t):return sum((((a>>i&255)*(256-t)+(b>>i&255)*t)>>8)<<i for i in (0,8,16,24))
    for _,_,x,y,w,h,rad,a,b,opacity,tex,axis in rects:
        for j in range(h):
            for i in range(w):
                dx=max(rad-i,i-(w-1-rad),0);dy=max(rad-j,j-(h-1-rad),0)
                if dx*dx+dy*dy>rad*rad:continue
                num,den=(i,w-1) if axis==0 else (j,h-1)
                color=a if axis==2 or not den else mix(a,b,num*256//den)
                if (i^j)&1:color=mix(color,0xffffff,tex)
                k=(y+j)*W+x+i;p[k]=mix(p[k],color,opacity)
    for x,y,color,s in lines:
        r=o.run(s);assert [q[:4] for q in run(s)]==r
        oracle_pixel(p,W,H,x,y,color,256,[(*q,0,0) for q in r])
    rendered=subprocess.run([HERE/"fixtures/bengali-render"],capture_output=True,timeout=5)
    assert rendered.returncode==0 and rendered.stdout==struct.pack("<"+"I"*len(p),*p)
    from PIL import Image
    if len(sys.argv)>2:Image.frombytes("RGB",(W,H),rendered.stdout,"raw","BGRX").save(sys.argv[2])
    rows["native_scene_hb_exact_lines"]=len(lines);rows["native_scene_exact_pixels"]=W*H
    base=(ROOT/"r30cb/fixtures/grapheme.pzc").read_bytes();cat=(HERE/"fixtures/bengali.pzc").read_bytes()
    assert cat[24:24+56*42]==base[24:24+56*42]
    assert cat[24+56*47:24+56*47+len(base)-24-56*42]==base[24+56*42:]
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0];new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        for d,n in (("r30a","graphics-demo"),("r30b","surface-demo"),("r30c","text-editor"),("r30c","text-renderer"),("r30ca","native-editor"),("r30cb","grapheme-editor"),("r30cb","grapheme-offsets")):
            rebuild((ROOT/d/"fixtures"/(n+".pzs")).read_bytes(),(ROOT/d/"fixtures"/n).read_bytes())
    rows["legacy_exact_rebuilds"]=16
    o.close();return rows
if __name__=="__main__":
    r=main();print(r);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+"\n")
