"""External state transition, layout bound, keymap and prior SDK verification."""
import ctypes as C,mmap,struct,sys,json,random,hashlib,subprocess,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(path,*args):
    b=path.read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def main():
    counts={};rng=random.Random(30145)
    edit=native(HERE/"fixtures/145.bin",P,Q,Q,Q,P,Q)
    keys=native(HERE/"fixtures/146.bin",Q,Q)
    old=native(ROOT/"r30cb/fixtures/136.bin",P,Q,Q,Q,P,Q)
    oldkeys=native(ROOT/"r30ca/fixtures/132.bin",Q,Q)
    shape=native(ROOT/"r30cc/fixtures/139.bin",P,Q,P,Q,P,Q)
    tabraw=(ROOT/"r30cc/fixtures/bengali.pzb").read_bytes();graw=(ROOT/"r30cb/fixtures/grapheme.pzg").read_bytes()
    tab=C.create_string_buffer(tabraw);gt=C.create_string_buffer(graw);desc=(Q*4)(C.addressof(tab),len(tabraw),C.addressof(gt),len(graw))
    def state(s,c,a,clip=""):
        t=s.encode();b=clip.encode()
        return struct.pack("<4I",len(t),c,a,len(b))+bytes(16)+t.ljust(1024,b"\0")+b.ljust(1024,b"\0")
    def check(initial,op,shift,t,width):
        raw=t if isinstance(t,bytes) else t.encode()
        src=C.create_string_buffer(raw);p=C.addressof(src) if raw else 0
        d=(Q*7)(*desc,p,len(raw),width);prior=(Q*4)(desc[2],desc[3],p,len(raw))
        e=C.create_string_buffer(initial,2080);r=old(e,2080,op,shift,prior,32)
        expected=initial
        if r==0:
            n=struct.unpack_from("<I",e.raw)[0];glyphs=C.create_string_buffer(24*3072)
            r=shape(C.byref(e,32),n,desc,32,glyphs,3072)
            if r>=0:
                g=list(struct.iter_unpack("<IiiiII",glyphs.raw[:24*r]));px=(sum(q[1] for q in g)*32+500)//1000
                if any(q[1]<0 or q[1]>4096 for q in g):r=-22
                elif px>width:r=-28
                else:r=0;expected=e.raw
        b=C.create_string_buffer(b"X"+initial+b"Y",2082)
        actual=edit(C.byref(b,1),2080,op,shift,d,56)
        assert actual==r and b.raw==b"X"+expected+b"Y",(actual,r,op,shift,t,width,initial[:32],b.raw[1:17],expected[:16])
        return expected,r
    pool=["ক","ি","্","ষ","ক্ষ","বাংলা","বাংলাদেশ","শিক্ষা","প্রগতি","স্কুল","ক্ক","গু","রু","কঁ","কৌ"," ","।","😀","A","ক্খ","াা",""]
    passed=refused=0
    for _ in range(160):
        s=state("",0,0)
        width=rng.choice((0,20,64,256,544,1024))
        for __ in range(75):
            op=rng.randrange(1,12);shift=rng.randrange(2) if op<=4 else 0
            t=rng.choice(pool) if op==6 else ""
            s,r=check(s,op,shift,t,width)
            if r==0:passed+=1
            else:refused+=1
    counts["randomized_transactions_committed"]=passed;counts["randomized_transactions_refused_atomic"]=refused
    cases=[(state("কি",2,2),7,0,"",544),(state("ক্ষ",3,3),1,0,"",544),(state("ক্ষ",3,0),6,0,b"\xff",544),(state("ক্ষ",3,0),6,0,"A",544),(state("ক্ষ",3,0),6,0,"ক্খ",544),(state("ক্ষ",3,0),6,0,"ক "*200,544),(state("ক্ষ",3,0),10,0,"",0),(state("",0,0),6,0,"ক",25),(state("",0,0),6,0,"ক",26),(state("কি",1,1),1,0,"",544),(state("ক্ষ",3,0),12,0,"",544),(state("ক্ষ",3,0),6,1,"ক",544)]
    for x in cases:check(*x)
    counts["specific_transaction_cases"]=len(cases)
    base=state("ক্ষ",3,0);s=C.create_string_buffer(base,2080);d=(Q*7)(*desc,0,0,544)
    invalid=[(None,2080,1,0,d,56),(s,2079,1,0,d,56),(s,2080,1,0,None,56),(s,2080,1,0,d,55),(s,2080,1,0,s,56)]
    for args in invalid:assert edit(*args)==-22 and s.raw==base
    for i,v in [(0,0),(1,len(tabraw)-1),(2,0),(3,len(graw)-1),(4,C.addressof(s)),(5,1025),(6,1025)]:
        b=(Q*7)(*d);b[i]=v
        if i==4:b[5]=1
        assert edit(s,2080,6,0,b,56)==-22 and s.raw==base
    counts["descriptor_refusals"]=len(invalid)+7
    n=0
    for cp in range(0x980,0xa00):
        for mod in range(256):
            x=0x1000000|cp;ref=0 if mod&0xec else 0x30006|(int.from_bytes(chr(cp).encode(),"little")<<32)
            assert keys(x,mod)==ref,(hex(x),mod,keys(x,mod),ref);n+=1
    counts["bengali_keysym_cases"]=n
    n=0
    for sym in list(range(0x100))+[0xff51,0xff53,0xff50,0xff57,0xff08,0xffff,0x100097f,0x1000a00,0xffffffff]:
        for mod in range(256):assert keys(sym,mod)==oldkeys(sym,mod);n+=1
    counts["legacy_keymap_exact_cases"]=n
    # Pinned font-derived glyph envelope proves admitted width fits editor canvas.
    # Geometry 142 bounds nonnegative advances; rounding is half away for raster.
    mask=(ROOT/"r30cc/fixtures/bengali.pzm").read_bytes();_,n,r=struct.unpack_from("<8sII",tabraw)
    def scale(x):return (abs(x)*32+500)//1000*(1 if x>=0 else -1)
    maxright=0;minleft=0;miny=0;maxy=0;glyph_count=0
    for i in range(r):
        p=16+n*8+i*32;_,c,_=struct.unpack_from("<IHH",tabraw,p)
        for gid,adv,dx,dy in struct.iter_unpack("<Hhhh",tabraw[p+8:p+8+c*8]):
            off,w,h,bx,by,size=struct.unpack_from("<IHHhhI",mask,16+gid*16)
            assert 0<=adv<=4096 and -4096<=dx<=4096 and -4096<=dy<=4096
            if size:
                # For pen>=0, round(pen+dx)-round(pen) differs from round(dx) by <=1.
                minleft=min(minleft,scale(dx)+bx-1);maxright=max(maxright,scale(dx)+bx+w+1)
                miny=min(miny,-scale(dy)+by);maxy=max(maxy,-scale(dy)+by+h)
                glyph_count+=1
    assert 40+minleft>=0 and 40+544+maxright<=640 and 120+miny>=0 and 120+maxy<=320
    counts["font_ink_envelope_glyph_records"]=glyph_count
    counts["font_ink_extents"]={"left":minleft,"right":maxright,"top":miny,"bottom":maxy}
    basecat=(ROOT/"r30cd/fixtures/visual.pzc").read_bytes();cat=(HERE/"fixtures/shaped-edit.pzc").read_bytes()
    assert cat[24:24+56*50]==basecat[24:24+56*50]
    assert cat[24+56*52:24+56*52+len(basecat)-24-56*50]==basecat[24+56*50:]
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0];new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        for d,n in (("r30a","graphics-demo"),("r30b","surface-demo"),("r30c","text-editor"),("r30c","text-renderer"),("r30ca","native-editor"),("r30cb","grapheme-editor"),("r30cb","grapheme-offsets"),("r30cc","bengali-shape"),("r30cc","bengali-render"),("r30cd","bengali-visual"),("r30cd","selection-render")):
            rebuild((ROOT/d/"fixtures"/(n+".pzs")).read_bytes(),(ROOT/d/"fixtures"/n).read_bytes())
    counts["legacy_exact_rebuilds"]=20
    return counts
if __name__=="__main__":
    r=main();print(r,flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+"\n")
