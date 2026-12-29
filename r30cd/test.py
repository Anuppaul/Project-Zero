"""External independent geometry, HarfBuzz and byte-boundary tests."""
import ctypes as C,mmap,random,struct,sys,json,subprocess,hashlib,tarfile,tempfile,itertools
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r30cc"))
from hb_oracle import Oracle
from font_data import FONT
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(path,*args):
    b=path.read_bytes();m=mmap.mmap(-1,len(b),prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));assert C.CDLL(None).mprotect(P(p),C.c_size_t(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def pack_g(records):return b"".join(struct.pack("<IiiiII",*x) for x in records)
def pack_b(records):return b"".join(struct.pack("<II",*x) for x in records)
def reference(records):
    n=0;out=[(0,0)]
    for (_,end),items in itertools.groupby(records,key=lambda q:q[4:6]):
        n+=sum(q[1] for q in items);out.append((end,(n*32+500)//1000))
    return out
def main():
    layout=native(HERE/"fixtures/142.bin",P,Q,Q,P,Q)
    hit=native(HERE/"fixtures/143.bin",P,Q,S)
    select=native(HERE/"fixtures/144.bin",P,Q,Q,Q)
    shape=native(ROOT/"r30cc/fixtures/139.bin",P,Q,P,Q,P,Q)
    tab=C.create_string_buffer((ROOT/"r30cc/fixtures/bengali.pzb").read_bytes());gt=C.create_string_buffer((ROOT/"r30cb/fixtures/grapheme.pzg").read_bytes())
    desc=(Q*4)(C.addressof(tab),len(tab)-1,C.addressof(gt),len(gt)-1)
    # create_string_buffer on bytes has one trailing NUL not part of the assets.
    def shaped(s):
        t=s.encode();b=C.create_string_buffer(t);out=C.create_string_buffer(24*3072)
        n=shape(b,len(t),desc,32,out,3072);assert n>=0,(s,n)
        return list(struct.iter_unpack("<IiiiII",out.raw[:n*24]))
    counts={};rng=random.Random(30144)
    def check(g,length):
        raw=pack_g(g);buf=C.create_string_buffer(raw);expect=reference(g);size=len(expect)
        out=C.create_string_buffer(b"X"*(8*1025+16),8*1025+16)
        assert layout(buf,len(g),length,None,0)==size
        assert layout(buf,len(g),length,C.byref(out,8),1025)==size
        assert out.raw[:8]==b"X"*8 and out.raw[8+8*size:]==b"X"*(len(out)-8-8*size)
        assert list(struct.iter_unpack("<II",out.raw[8:8+8*size]))==expect
        return expect
    words=["বাংলা","বাংলাদেশ","শিক্ষা","প্রগতি","স্কুল","ক্ষতি","ক্তি","প্রকৃতি","জ্ঞান","কৌ","কো","গু","রু","কঁ","কু","কী","কে","কৈ","কং","কঃ","ক্","ক্ক","ক্ট","ক্ত্র","স্ত্র","ত্র","শ্র","ক্র","বাংলা শিক্ষা","বাংলাদেশ প্রগতি","ক্ষতি জ্ঞান","কা কি কী কু কূ কৃ কে কৈ কো কৌ",""]
    o=Oracle(FONT)
    # Use HarfBuzz glyph advances; independent Unicode regex grapheme boundaries.
    import importlib.util
    sys.path.insert(0,str(ROOT/"r30cb"))
    spec=importlib.util.spec_from_file_location("grapheme_reference",ROOT/"r30cb/test.py");gr=importlib.util.module_from_spec(spec);spec.loader.exec_module(gr)
    props=gr.properties()
    def hb_expected(s):
        records=shaped(s);hb=o.run(s);assert [q[:4] for q in records]==hb
        breaks=[len(s[:i].encode()) for i in gr.oracle(s,props)]
        assert [v[0] for v in reference(records)]==breaks,(s,breaks,reference(records))
        return records
    for s in words:check(hb_expected(s),len(s.encode()))
    counts["harfbuzz_and_grapheme_layout_cases"]=len(words)
    check(shaped(" "*1024),1024);counts["maximum_native_text"]=1
    hit_n=sel_n=0
    for i in range(1200):
        g=[];off=0
        for k in range(rng.randrange(0,65)):
            end=off+rng.randrange(1,8)
            for _ in range(rng.randrange(1,4)):
                g.append((rng.randrange(679),rng.randrange(4097),rng.randrange(-4096,4097),rng.randrange(-4096,4097),off,end))
            off=end
        exp=check(g,off);b=C.create_string_buffer(pack_b(exp));d=dict(exp)
        for x in [-2**63,-1,0,2**63-1,exp[-1][1],*([rng.randrange(-10,exp[-1][1]+11) for _ in range(12)])]:
            expected=0 if x<0 else min(exp,key=lambda q:(abs(q[1]-x),-q[0]))[0]
            assert hit(b,len(exp),x)==expected,(exp,x,expected,hit(b,len(exp),x));hit_n+=1
        for _ in range(12):
            a,c=rng.choices(list(d),k=2);lo,hi=sorted((d[a],d[c]))
            assert select(b,len(exp),a,c)==lo|(hi<<32);sel_n+=1
        if off>0:
            for v in range(off):
                if v not in d:assert select(b,len(exp),0,v)==-34;sel_n+=1
                if v not in d:break
    counts["synthetic_layout_oracles"]=1200;counts["hit_oracles"]=hit_n;counts["selection_oracles"]=sel_n
    g=[(0,0,0,0,0,1),(1,0,0,0,1,2),(2,16,0,0,2,3),(3,0,0,0,3,4)]
    exp=check(g,4);b=C.create_string_buffer(pack_b(exp))
    for x in (-1,0,1,2):assert hit(b,len(exp),x)==(0 if x<0 else min(exp,key=lambda q:(abs(q[1]-x),-q[0]))[0])
    counts["zero_width_and_tie_cases"]=5
    g=[(1,4096,0,0,i,i+1) for i in range(1024) for _ in range(3)]
    exp=check(g,1024);assert exp[-1]==(1024,402653);counts["maximum_geometry_records"]=1
    bad=[([(679,0,0,0,0,1)],1),([(0,-1,0,0,0,1)],1),([(0,4097,0,0,0,1)],1),([(0,1,4097,0,0,1)],1),([(0,1,0,-4097,0,1)],1),([(0,1,0,0,1,2)],2),([(0,1,0,0,0,0)],1),([(0,1,0,0,0,2)],1),([(0,1,0,0,0,1)],2),([(0,1,0,0,0,1),(0,1,0,0,0,2)],2),([(0,1,0,0,0,1)]*4,1),([(0,1,0,0,0,1),(0,1,0,0,2,3)],3),([],1)]
    out=C.create_string_buffer(b"Z"*64,64)
    for g,length in bad:
        b=C.create_string_buffer(pack_g(g));assert layout(b,len(g),length,out,8)==-22 and out.raw==b"Z"*64
    b=C.create_string_buffer(pack_g([(1,32,0,0,0,1)]));orig=b.raw
    for args,e in [((b,1,1,out,1),-28),((b,1,1,b,2),-22),((None,1,1,out,8),-22),((b,3073,1,out,8),-22),((b,1,1025,out,8),-22),((b,1,1,None,8),-22),((b,1,1,out,0),-22),((b,1,1,out,1026),-22),((2**64-8,1,1,out,8),-22),((b,1,1,2**64-8,8),-22)]:
        assert layout(*args)==e and out.raw==b"Z"*64 and b.raw==orig
    counts["layout_fail_atomicity_cases"]=len(bad)+10
    invalid=[[],[(1,0)],[(0,1)],[(0,0),(0,1)],[(0,0),(2,3),(1,4)],[(0,0),(1,3),(2,2)],[(0,0),(1025,1)],[(0,0),(1,402654)]]
    for v in invalid:
        b=C.create_string_buffer(pack_b(v));assert hit(b,len(v),0)==-22 and select(b,len(v),0,0)==-22
    for fn in (hit,select):
        tail=(0,) if fn==hit else (0,0)
        for ptr,n in [(None,1),(2**64-4,1),(out,1026)]:assert fn(ptr,n,*tail)==-22
    counts["boundary_table_refusals"]=2*len(invalid)+6
    exe=HERE/"fixtures/bengali-visual";cli_n=0
    def closest(bound,x):return 0 if x<0 else min(bound,key=lambda q:(abs(q[1]-x),-q[0]))[0]
    for s in words+[" "*1024]:
        g=shaped(s);bound=reference(g);d=dict(bound)
        for x,y in [(0,bound[-1][1]),(2**63-1,-2**63),(-1,0),(rng.randrange(0,bound[-1][1]+1),rng.randrange(0,bound[-1][1]+1))]:
            p=subprocess.run([exe],input=struct.pack("<qq",x,y)+s.encode(),capture_output=True,timeout=5)
            a,c=closest(bound,x),closest(bound,y);lo,hi=sorted((d[a],d[c]))
            assert p.returncode==0 and p.stdout==struct.pack("<4I",a,c,lo,hi)+pack_b(bound),(s,x,y,p.returncode);cli_n+=1
    for raw in (b"",b" "*15,bytes(16)+b"\xff",bytes(16)+b" "*1025,bytes(16)+"বাংলা A".encode(),bytes(16)+"ক্খ".encode()):
        p=subprocess.run([exe],input=raw,capture_output=True,timeout=5);assert p.returncode==2 and not p.stdout;cli_n+=1
    p=subprocess.run([exe,"extra"],capture_output=True,timeout=5);assert p.returncode==1 and not p.stdout;cli_n+=1
    counts["actual_native_query_cli"]=cli_n
    # Imported scene specifications are data; independent pixel oracle.
    sys.path.insert(0,str(HERE))
    from demo import scene,W,H
    rects,lines,queries=scene();pixels=[0]*(W*H)
    def mix(a,b,t):return sum((((a>>i&255)*(256-t)+(b>>i&255)*t)>>8)<<i for i in (0,8,16,24))
    def rect(c):
        _,_,x,y,w,h,rad,a,b,opacity,tex,axis=c
        for j in range(h):
            for i in range(w):
                dx=max(rad-i,i-(w-1-rad),0);dy=max(rad-j,j-(h-1-rad),0)
                if dx*dx+dy*dy>rad*rad:continue
                num,den=(i,w-1) if axis==0 else (j,h-1)
                color=a if axis==2 or not den else mix(a,b,num*256//den)
                if (i^j)&1:color=mix(color,0xffffff,tex)
                k=(y+j)*W+x+i;pixels[k]=mix(pixels[k],color,opacity)
    for c in rects:rect(c)
    mask=(ROOT/"r30cc/fixtures/bengali.pzm").read_bytes()
    def scale(x):return (abs(x)*32+500)//1000*(1 if x>=0 else -1)
    for i,(x,y,color,s) in enumerate(lines):
        g=hb_expected(s);bound=reference(g);d=dict(bound)
        if i in queries:
            a,c=(closest(bound,q) for q in queries[i]);lo,hi=sorted((d[a],d[c]))
            if hi>lo:rect([W,H,x+lo,y-30,hi-lo,38,0,0xdac6f1,0xdac6f1,256,0,2])
        pen=0
        for gid,adv,dx,dy,_,_ in g:
            off,gw,gh,bx,by,n=struct.unpack_from("<IHHhhI",mask,16+gid*16)
            gx=x+scale(pen+dx)+bx;gy=y-scale(dy)+by
            if n:
                assert 0<=gx<=W-gw and 0<=gy<=H-gh
                for j in range(gh):
                    for k in range(gw):
                        v=mask[off+j*gw+k];t=v+(v>>7);p=(gy+j)*W+gx+k
                        pixels[p]=mix(pixels[p],color,t)
            pen+=adv
        if i in queries:rect([W,H,x+d[c],y-31,2,39,0,0x7451a1,0x7451a1,256,0,2])
    p=subprocess.run([HERE/"fixtures/selection-render"],capture_output=True,timeout=5)
    expect=struct.pack("<"+"I"*len(pixels),*pixels)
    assert p.returncode==0 and p.stdout==expect,(p.returncode,len(p.stdout),next((i for i,(a,b) in enumerate(zip(p.stdout,expect)) if a!=b),None))
    from PIL import Image
    if len(sys.argv)>2:Image.frombytes("RGB",(W,H),p.stdout,"raw","BGRX").save(sys.argv[2])
    counts["native_scene_hb_exact_lines"]=len(lines);counts["native_scene_exact_pixels"]=W*H
    base=(ROOT/"r30cc/fixtures/bengali.pzc").read_bytes();cat=(HERE/"fixtures/visual.pzc").read_bytes()
    assert cat[24:24+56*47]==base[24:24+56*47]
    assert cat[24+56*50:24+56*50+len(base)-24-56*47]==base[24+56*47:]
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0];new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        for d,n in (("r30a","graphics-demo"),("r30b","surface-demo"),("r30c","text-editor"),("r30c","text-renderer"),("r30ca","native-editor"),("r30cb","grapheme-editor"),("r30cb","grapheme-offsets"),("r30cc","bengali-shape"),("r30cc","bengali-render")):
            rebuild((ROOT/d/"fixtures"/(n+".pzs")).read_bytes(),(ROOT/d/"fixtures"/n).read_bytes())
    counts["legacy_exact_rebuilds"]=18
    o.close();return counts
if __name__=="__main__":
    r=main();print(r,flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+"\n")
