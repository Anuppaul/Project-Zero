"""Literal machine-code text primitives; bytes/catalog layout external only."""
import struct,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
FONT_PIN="71d27adb8251006f648b3b4b3fdef328e9a9864c9ef3c0f8fbe816cf3413a445"
PIN="7d5ac632267fd7d18402cae2f4207ea5d466742aa73b5348b090ff6dc6c8e14e"
def entries(raw):
    assert sha(raw).hex()==PIN
    m,t,n,size,r=struct.unpack_from("<8s4I",raw);assert (m,t,n,r)==(b"PZCAT01\0",1,28,0)
    p=24+56*n;assert p+size==len(raw);out=[]
    for i in range(n):
        o=24+i*56;id,v,s,al,k,r=struct.unpack_from("<6I",raw,o);b=raw[p:p+s];p+=s
        assert r==0 and sha(b)==raw[o+24:o+56];out.append((id,v,b,al,k))
    assert p==len(raw);return out
def catalog(entries):
    payload=b"".join(x[2] for x in entries)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(entries),len(payload),0)+b"".join(struct.pack("<6I",i,v,len(b),al,k,0)+sha(b) for i,v,b,al,k in entries)+payload
def ops(a,p=""):
    return a.h,lambda x:a.label(p+x),lambda op,x:a.rel(op,p+x)
def decoder(a,p=""):
    h,L,j=ops(a,p);z=lambda x:j("0f84",x);jb=lambda x:j("0f82",x);ja=lambda x:j("0f87",x);go=lambda x:j("e9",x)
    # input ptr, len; output scalar low dword, bytes consumed high dword.
    h("4881fe00000100");ja("bad");h("4885f6");z("empty");h("4885ff");z("bad")
    h("4889f8 4801f0");jb("bad");h("0fb607 83f87f");ja("multi")
    h("48b90000000001000000 4809c8 c3")
    L("multi");h("3dc2000000");jb("mal");h("3ddf000000");ja("three")
    h("83e01f b902000000 41b880000000");go("length")
    L("three");h("3def000000");ja("four");h("83e00f b903000000 41b800080000");go("length")
    L("four");h("3df4000000");ja("mal");h("83e007 b904000000 41b800000100")
    L("length");h("4839ce");jb("mal");h("41b901000000")
    L("loop");h("420fb6140f 4189d2 4181e2c0000000 4181fa80000000");j("0f85","mal")
    h("c1e006 83e23f 09d0 41ffc1 4139c9");jb("loop")
    h("4439c0");jb("mal");h("3dffff1000");ja("mal");h("3d00d80000");jb("valid");h("3dffdf0000");j("0f86","mal")
    L("valid");h("48c1e120 4809c8 c3")
    L("empty");h("31c0 c3");L("bad");h("48c7c0eaffffff c3");L("mal");h("48c7c0acffffff c3")
def offset_bytes(a,p=""):
    h,L,j=ops(a,p);z=lambda x:j("0f84",x);nz=lambda x:j("0f85",x);ja=lambda x:j("0f87",x);go=lambda x:j("e9",x)
    h("4881fe00000100");ja("bad");h("4885f6");z("empty");h("4885ff");z("bad");h("4889f8 4801f0");j("0f82","bad")
    h("53 4154 4155 4156 4157 4883ec10 48893424 4989fc 4989f5 4989d6 4531ff 48c7c3ffffffff")
    L("loop");h("4d39f7");nz("not_index");h("488b1c24 4c29eb")
    L("not_index");h("4d85ed");z("finish")
    h("4c89e7 4c89ee");j("e8","decode");h("4885c0");j("0f88","done")
    h("48c1e820 4901c4 4929c5 49ffc7");go("loop")
    L("finish");h("4885db");j("0f88","range");h("4889d8");go("done")
    L("range");h("48c7c0deffffff")
    L("done");h("4883c410 415f 415e 415d 415c 5b c3")
    L("empty");h("4885d2");nz("empty_range");h("31c0 c3")
    L("empty_range");h("48c7c0deffffff c3");L("bad");h("48c7c0eaffffff c3")
    L("decode");decoder(a,p+"d.")
def components():
    a=Image();decoder(a);decode=a.finish()
    a=Image();offset_bytes(a);index=a.finish()
    # 125: replace(buf,capacity,old_len,start_scalar,end_scalar,insert descriptor).
    a=Image();h,L,j=ops(a);z=lambda x:j("0f84",x);nz=lambda x:j("0f85",x);ja=lambda x:j("0f87",x);jb=lambda x:j("0f82",x);go=lambda x:j("e9",x)
    h("4885ff");z("early");h("4d85c9");z("early");h("4881fe00000100");ja("early");h("4839f2");ja("early")
    h("4889f8 4801f0");jb("early");h("4c39c1");ja("range.early")
    h("53 4154 4155 4156 4157 4883ec40 4989fc 4989f5 4989d6 4989cf 4c89442400 498b01 4889442408 498b4108 4889442410")
    # insert nonempty span disjoint from entire capacity; numeric bounds.
    h("4881f800000100");ja("bad");h("4885c0");z("validate")
    h("488b4c2408 4885c9");z("bad");h("4801c8");jb("bad");h("4c39e0");j("0f86","validate")
    h("4b8d042c 4839c1");jb("bad")
    L("validate");h("4c89e7 4c89f6 4c89fa");j("e8","offset");h("4885c0");j("0f88","done");h("4889442418")
    h("4c89e7 4c89f6 488b1424");j("e8","offset");h("4885c0");j("0f88","done");h("4889442420")
    # validate entire insertion via offset 0, no mutation until done.
    h("488b7c2408 488b742410 31d2");j("e8","offset");h("4885c0");j("0f88","done")
    h("4c89f0 482b442420 4803442418 4803442410 4c39e8");ja("space");h("4889442428")
    # dest tail = start + insertion; source tail = end. Copy backward only if dest > src.
    h("488b442418 4803442410 488b4c2420 4c89f2 4829ca 498d3c04 498d340c 4889d1 4885c9");z("insert")
    h("4839f7");j("0f86","forward");h("488d7c0fff 488d740eff fd f3a4 fc");go("insert")
    L("forward");h("fc f3a4")
    L("insert");h("498bfc 48037c2418 488b742408 488b4c2410 fc f3a4 488b442428");go("done")
    L("space");h("48c7c0e4ffffff");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4883c440 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3");L("range.early");h("48c7c0deffffff c3")
    L("offset");offset_bytes(a,"o.");replace=a.finish()
    # 126: selection copy into caller-owned clipboard buffer; byte length.
    a=Image();h,L,j=ops(a)
    h("4839ca");ja("range.early");h("4981f900000100");ja("early");h("53 4154 4155 4156 4157 4883ec20 4989fc 4989f5 4989d6 4989cf 4c89442400 4c894c2408")
    h("4c89e7 4c89ee 4c89f2");j("e8","offset");h("4885c0");j("0f88","done");h("4889c3")
    h("4c89e7 4c89ee 4c89fa");j("e8","offset");h("4885c0");j("0f88","done")
    h("4829d8 483b442408");ja("space");h("4885c0");z("done");h("4889442410 488b3c24 4885ff");z("bad")
    h("4889fa 4801c2");jb("bad");h("498d341c 4889c1 4839f7");j("0f86","forward")
    h("488d7c0fff 488d740eff fd f3a4 fc");go("copied")
    L("forward");h("fc f3a4");L("copied");h("488b442410");go("done")
    L("space");h("48c7c0e4ffffff");go("done");L("bad");h("48c7c0eaffffff")
    L("done");h("4883c420 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3");L("range.early");h("48c7c0deffffff c3");L("offset");offset_bytes(a,"o.");copy=a.finish()
    # 127: A8 glyph blend into RGBX (12 u32 fields plus pointer). See ABI.
    # dest, count, descriptor pointer; fields W,H,x,y,w,h,color,opacity,
    # mask pointer at 32, mask length at 40. exact count, disjoint mask.
    a=Image();h,L,j=ops(a)
    h("4885ff");z("early");h("4885d2");z("early")
    h("53 4154 4155 4156 4157 4883ec40 4989fc 4989f3 4989e5 4889d6 4889e7 b906000000 fc f348a5")
    for o in (0,4,16,20):
        h("418b45"+f"{o:02x}"+" 85c0");z("bad");h("3d00040000");ja("bad")
    h("418b4500 410faf4504 4939c3");nz("bad")
    h("418b4508 413b4500");ja("bad");h("41034510 413b4500");ja("bad")
    h("418b450c 413b4504");ja("bad");h("41034514 413b4504");ja("bad")
    h("418b4518 a9000000ff");nz("bad");h("41817d1c00010000");ja("bad")
    h("418b4510 410faf4514 493b4528");nz("bad")
    h("498b4d20 4885c9");z("bad");h("4801c8");jb("bad");h("4889442430")
    h("418b4500 410faf4504 498d0484 4c39e0");jb("bad")
    h("4839c8");j("0f86","distinct");h("4c3b642430");jb("bad")
    L("distinct");h("4531f6")
    L("row");h("4489f0 4103450c 410faf4500 41034508 498d1c84 4531ff")
    L("pixel");h("4489f0 410faf4510 4401f8 498b4d20 0fb60401 89c2 c1e807 01d0 410faf451c c1e808 89c2 418b7518 428b3cbb 81e7ffffff00")
    j("e8","mix");h("428904bb 41ffc7 453b7d10");jb("pixel");h("41ffc6 453b7514");jb("row")
    h("31c0");go("done");L("bad");h("48c7c0eaffffff")
    L("done");h("4883c440 415f 415e 415d 415c 5b c3");L("early");h("48c7c0eaffffff c3")
    L("mix")
    # Exact RGBX mix reused as frozen native 115 bytes, no relocations outside.
    a.b.extend((ROOT/"r30a/fixtures/115.bin").read_bytes());glyph=a.finish()
    # 128: sorted key lookup (u32 scalar array), bounded binary search.
    a=Image();h,L,j=ops(a)
    h("4881fe00001000");ja("bad");h("4885f6");z("miss");h("4885ff");z("bad")
    h("488d04b7 4839f8");jb("bad");h("81faffff1000");ja("bad")
    h("81fa00d80000");jb("valid");h("81faffdf0000");j("0f86","bad")
    L("valid");h("4531c0 4189f1")
    L("loop");h("4539c8");j("0f83","miss");h("438d0408 d1e8 8b0c87 39d1");z("found");jb("greater");h("4189c1");go("loop")
    L("greater");h("448d4001");go("loop")
    L("found");h("c3");L("miss");h("48c7c0feffffff c3");L("bad");h("48c7c0eaffffff c3");lookup=a.finish()
    # 129: strict scalar-count x fixed advance; no shaping claim.
    a=Image();h,L,j=ops(a)
    h("81fa00040000");ja("bad");h("4881fe00000100");ja("bad")
    h("4885f6");z("empty");h("4885ff");z("bad");h("4889f8 4801f0");jb("bad")
    h("53 4154 4155 4156 4157 4989fc 4989f5 4189d6 4531ff")
    L("loop");h("4c89e7 4c89ee");j("e8","decode");h("4885c0");j("0f88","done")
    h("48c1e820 4901c4 4929c5 41ffc7 4d85ed");nz("loop")
    h("4489f8 410fafc6")
    L("done");h("415f 415e 415d 415c 5b c3");L("empty");h("31c0 c3");L("bad");h("48c7c0eaffffff c3")
    L("decode");decoder(a,"d.");measure=a.finish()
    return [(123,decode),(124,index),(125,replace),(126,copy),(127,glyph),(128,lookup),(129,measure)]
def build(out):
    out.mkdir(parents=True,exist_ok=True)
    base=entries((ROOT/"r30b/fixtures/surface.pzc").read_bytes());new=components()
    for i,b in new:
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n")
    font=(Path(__file__).resolve().parent/"fixtures/font.pzf").read_bytes();assert sha(font).hex()==FONT_PIN
    (out/"font.pzf").write_bytes(font)
    cat=catalog(base+[(i,1,b,16,0) for i,b in new]+[(130,1,font,16,1)]);(out/"text.pzc").write_bytes(cat)
    print("catalog",sha(cat).hex(),"components",[(i,len(b)) for i,b in new])
if __name__=="__main__":build(Path(sys.argv[1]))
