"""External literal instruction layout, SDK catalog/request packing only."""
import hashlib,struct,sys,tarfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN="361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105"
def mix(a,prefix=""):
    h,L,j=a.h,a.label,a.rel
    h("81fa00010000");j("0f87",prefix+"bad")
    h("41b800010000 4129d0 4531c9 b904000000")
    L(prefix+"loop");h("89f8 25ff000000 410fafc0 4189f2 4181e2ff000000 440fafd2 4401d0 c1e808 4109c1 41c1c908 c1ef08 c1ee08 ffc9");j("0f85",prefix+"loop")
    h("4489c8 c3");L(prefix+"bad");h("48c7c0eaffffff c3")
def components():
    a=Image();mix(a);blend=a.finish()
    # 116: smoothstep Q16, unsigned t <= 65536, 64-bit intermediate.
    a=Image();h,L,j=a.h,a.label,a.rel
    h("81ff00000100");j("0f87","bad")
    h("89f8 480fafc0 b900000300 8d143f 29d1 480fafc1 48c1e820 c3")
    L("bad");h("48c7c0eaffffff c3");ease=a.finish()
    # 117: width * value / maximum, checked, exact unsigned arithmetic.
    a=Image();h,L,j=a.h,a.label,a.rel
    h("85d2");j("0f84","bad");h("39d6");j("0f87","bad")
    h("89d1 89f8 89f6 480fafc6 31d2 48f7f1 c3")
    L("bad");h("48c7c0eaffffff c3");scale=a.finish()
    # 118: RGBX rounded rectangle rasterizer, bounded, snapshot descriptor.
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda x:j("0f84",x);nz=lambda x:j("0f85",x);ja=lambda x:j("0f87",x);jb=lambda x:j("0f82",x);go=lambda x:j("e9",x)
    h("4885ff");z("early");h("4885d2");z("early")
    h("53 4154 4155 4156 4157 4883ec40 4989fc 4989f3 4989e5 4889d6 4889e7 b906000000 fc f348a5")
    # W,H,w,h in [1,1024]; x,y unsigned; rectangle fully inside.
    for o in (0,4,16,20):
        h("418b45"+f"{o:02x}"+" 85c0");z("bad");h("3d00040000");ja("bad")
    h("418b4500 410faf4504 4939c3");nz("bad")
    h("418b4508 413b4500");ja("bad");h("41034510 413b4500");ja("bad")
    h("418b450c 413b4504");ja("bad");h("41034514 413b4504");ja("bad")
    for o in (16,20):
        h("418b45"+f"{o:02x}"+" d1e8 413b4518");jb("bad")
    for o in (28,32):
        h("418b45"+f"{o:02x}"+" a9000000ff");nz("bad")
    h("41817d2400010000");ja("bad");h("41837d2820");ja("bad");h("41837d2c02");ja("bad")
    # Base pixel end pointer checked for numerical wrap.
    h("418b4500 410faf4504 498d0484 4c39e0");jb("bad")
    h("4531f6")
    L("row");h("4489f0 4103450c 410faf4500 41034508 498d1c84 4531ff")
    # Radius clipping, dx = max(r-x, x-(w-1-r),0), dy likewise.
    L("pixel");h("418b4518 4439f8");ja("dx.left")
    h("4489f8 41034518 412b4510 ffc0");j("0f89","dx.ready");h("31c0");go("dx.ready")
    L("dx.left");h("4429f8")
    L("dx.ready");h("0fafc0 89442430")
    h("418b4518 4439f0");ja("dy.top")
    h("4489f0 41034518 412b4514 ffc0");j("0f89","dy.ready");h("31c0");go("dy.ready")
    L("dy.top");h("4429f0")
    L("dy.ready");h("0fafc0 03442430 418b4d18 0fafc9 39c8");ja("next")
    # axis = horizontal(0), vertical(1), solid(2); one-pixel dimension uses c0.
    h("41837d2c02");z("solid")
    h("4489f8 418b4d10 41837d2c00");z("axis");h("4489f0 418b4d14")
    L("axis");h("ffc9");z("solid");h("c1e008 31d2 f7f1 89c2 418b7d1c 418b7520");j("e8","mix.entry");go("texture")
    L("solid");h("418b451c")
    # Small deterministic checker texture: alternate towards white by t.
    L("texture");h("4489f9 4431f1 f6c101");z("opacity");h("418b5528 85d2");z("opacity")
    h("89c7 beffffff00");j("e8","mix.entry")
    L("opacity");h("89c6 428b3cbb 81e7ffffff00 418b5524");j("e8","mix.entry");h("428904bb")
    L("next");h("41ffc7 453b7d10");jb("pixel");h("41ffc6 453b7514");jb("row")
    h("31c0");go("done");L("bad");h("48c7c0eaffffff")
    L("done");h("4883c440 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("mix.entry");mix(a,"mix.");raster=a.finish()
    # 119: bounded DDA line, descriptor W,H,x0,y0,x1,y1,color.
    # Each interpolated integer coordinate is between validated endpoints.
    a=Image();h,L,j=a.h,a.label,a.rel
    h("4885ff");z("line.early");h("4885d2");z("line.early")
    h("53 4154 4155 4156 4157 4883ec40 4989fc 4989f3 4989e5 4889d6 4889e7 b907000000 fc f3a5")
    for o in (0,4):
        h("418b45"+f"{o:02x}"+" 85c0");z("line.bad");h("3d00040000");ja("line.bad")
    h("418b4500 410faf4504 4939c3");nz("line.bad")
    h("498d0484 4c39e0");jb("line.bad")
    for o,d in ((8,0),(12,4),(16,0),(20,4)):
        h("418b45"+f"{o:02x}"+" 413b45"+f"{d:02x}");j("0f83","line.bad")
    h("418b4518 a9000000ff");nz("line.bad")
    # dx/dy signed; n=max(abs(dx),abs(dy)); step starts at zero.
    h("418b4510 412b4508 89442420 99 31d0 29d0 4189c6 418b4514 412b450c 89442424 99 31d0 29d0 4139c6")
    j("0f83","line.count");h("4189c6")
    L("line.count");h("4531ff 4585f6");z("line.point")
    L("line.loop");h("8b442420 410fafc7 99 41f7fe 41034508 89442428 8b442424 410fafc7 99 41f7fe 4103450c")
    go("line.plot")
    L("line.point");h("418b4508 89442428 418b450c")
    L("line.plot");h("410faf4500 03442428 418b4d18 41890c84 4539f7");z("line.ok");h("41ffc7");go("line.loop")
    L("line.ok");h("31c0");go("line.done");L("line.bad");h("48c7c0eaffffff")
    L("line.done");h("4883c440 415f 415e 415d 415c 5b c3");L("line.early");h("48c7c0eaffffff c3")
    line=a.finish()
    return [(115,blend),(116,ease),(117,scale),(118,raster),(119,line)]
def catalog(entries):
    payload=b"".join(x[2] for x in entries)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(entries),len(payload),0)+b"".join(struct.pack("<6I",i,v,len(b),al,k,0)+sha(b) for i,v,b,al,k in entries)+payload
def parse(raw):
    assert sha(raw).hex()==PIN
    m,t,n,size,r=struct.unpack_from("<8s4I",raw);assert (m,t,r)==(b"PZCAT01\0",1,0)
    pos=24+56*n;assert pos+size==len(raw);out=[]
    for i in range(n):
        o=24+i*56;id,v,s,al,k,r=struct.unpack_from("<6I",raw,o);b=raw[pos:pos+s];pos+=s
        assert r==0 and sha(b)==raw[o+24:o+56];out.append((id,v,b,al,k))
    assert pos==len(raw);return out
def build(out):
    out.mkdir(parents=True,exist_ok=True)
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as f:
        names=f.getnames()
        p=next(n for n in names if n.endswith("/catalogs/catalog.pzc") or n=="catalogs/catalog.pzc")
        base=f.extractfile(p).read()
    entries=parse(base);new=components()
    for id,b in new:
        (out/f"{id}.bin").write_bytes(b);(out/f"{id}.hex").write_text(b.hex()+"\n")
    cat=catalog(entries+[(id,1,b,16,0) for id,b in new]);(out/"graphics.pzc").write_bytes(cat)
    print("catalog",sha(cat).hex(),"components",[(i,len(b)) for i,b in new])
if __name__=="__main__":build(Path(sys.argv[1]))
