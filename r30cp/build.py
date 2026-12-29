"""Literal x86-64 compiled-font rule application; external data layout only."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN="55d161df06920f1e1bececc376d93b60eb6b75859ea15df9d1092803f1ccb41c"
SHAPE_PIN="dceb0461f3034dae2981bf85abf7afd20d435f07533c64be22e7f6c48e1d2e29"
MASK_PIN="28cace05e57e8706e0dfbc4231e90cad57761b97a0ec63549a142a8c754bc6da"
BASES,RECIPES,SHAPE_SIZE,MASK_SIZE,GLYPHS,GRAPHEME_SIZE=879,11458,387272,427212,955,15656
FALLBACK_START,FALLBACK_COUNT,KERN_OFFSET,KERN_COUNT=679,276,373704,3392
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,82,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from("<6I",raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b"".join(b for _,_,b,_,_ in tab)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(tab),len(data),0)+b"".join(struct.pack("<6I",k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def old(i):return (ROOT/("r30cb" if i>=133 else "r30c")/"fixtures"/(str(i)+".bin")).read_bytes()
def unit():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);neg=lambda l:(h("4885c0"),j("0f88",l));go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    # text,len, trusted fixed-table pointer, word-initial flag, out ptr, capacity records.
    h("4885ff");z("early");h("4885f6");z("unsupported.early");h("4883fe20");ja("unsupported.early")
    h("4889f8 4801f0");jb("early");h("4885d2");z("early");h("4889d0 4805"+imm(SHAPE_SIZE));jb("early")
    h("83f901");ja("early");h("4983f903");ja("early");h("4d85c9");nz("out");h("4d85c0");nz("early");go("valid")
    L("out");h("4d85c0");z("early");h("4c89c8 48c1e004 4c01c0");jb("early")
    h("4839f8");j("0f86","table");h("4c8d1437 4d39d0");jb("early")
    L("table");h("4839d0");j("0f86","valid");h("4c8d92"+imm(SHAPE_SIZE)+" 4d39d0");jb("early")
    L("valid");h("53 4154 4155 4156 4157 4883ec50 4989fc 4989f5 4989d6 4d89c7 4c89cb 894c2440")
    h("48b8"+b"PZBNG003".hex()+" 493906");nz("bad");h("41817e08"+imm(BASES));nz("bad");h("41817e0c"+imm(RECIPES));nz("bad")
    h("c744244400000000")
    L("decode.loop");h("4d85ed");z("parse");h("837c244407");j("0f83","unsupported")
    h("4c89e7 4c89ee");call("decode");neg("done");h("8b4c2444 89048c 48c1e820 4901c4 4929c5 ff442444");go("decode.loop")
    L("parse");h("8b0424 83f820");z("space");h("3d64090000");z("danda");h("3d65090000");z("double")
    h("2d80090000 83f87f");ja("singleton");h("89c2");go("base.start")
    L("singleton");h("837c244401");z("single.scalar");h("837c244402");nz("unsupported")
    # Canonical two-scalar alias: base < 0x180; combining mark 0300..036F.
    h("8b0424 3d80010000");j("0f83","unsupported");h("8b542404 81fa00030000");jb("unsupported");h("81fa6f030000");ja("unsupported")
    h("c1e00c 09d0 0d00000005 89442448 31c9");go("suffix.done")
    L("single.scalar");h("8b0424 0d00000004 89442448 31c9");go("suffix.done")
    L("space");h("ba80000000");go("base.start")
    L("danda");h("ba81000000");go("base.start")
    L("double");h("ba82000000")
    L("base.start");h("41ba01000000 41bb01000000")
    L("base.more");h("418d4201 3b442444");j("0f83","base.end");h("42813c94cd090000");nz("base.end")
    h("4183fb03");j("0f83","unsupported");h("428b449404 2d80090000 83f87f");ja("unsupported")
    h("418d4bff 83c101 6bc907 d3e0 09c2 4183c202 41ffc3");go("base.more")
    L("base.end");h("4489d8 c1e018 09c2 89542448 8b442444 4429d0 31c9 85c0");z("suffix.done")
    h("83f801");z("suffix.one");h("83f802");nz("unsupported");h("42813c94be090000");nz("unsupported");h("42817c940482090000");nz("unsupported");h("b97f000000");go("suffix.done")
    L("suffix.one");h("428b0c94 81e980090000 83f97f");j("0f83","unsupported");h("85c9");z("unsupported")
    L("suffix.done");h("894c244c 498d7e10 be"+imm(BASES)+" 8b542448 b903000000");call("search");h("4885c0");z("unsupported")
    h("8b5004 c1e208 8b44244c d1e0 09c2 0b542440 498dbe"+imm(16+BASES*8)+" be"+imm(RECIPES)+" b905000000");call("search");h("4885c0");z("unsupported")
    h("0fb74804 85c9");z("bad");h("83f903");ja("bad");h("4885db");z("count");h("4839d9");ja("space.err")
    h("488d7008 4c89ff 89ca")
    L("emit");h("0fb706 8907 0fbf4602 894704 0fbf4604 894708 0fbf4606 89470c 4883c608 4883c710 ffca");nz("emit")
    L("count");h("89c8");go("done")
    # Search sorted fixed-stride key; ptr,count,key,shift. Return record pointer or 0.
    L("search");h("4531c0 4189f1")
    L("search.loop");h("4539c8");j("0f83","miss");h("438d0408 d1e8 4189c2 d3e0 4801f8 3910");z("search.ret");ja("search.upper")
    h("458d4201");go("search.loop")
    L("search.upper");h("4589d1");go("search.loop")
    L("miss");h("31c0");L("search.ret");h("c3")
    L("unsupported");h("48c7c0a1ffffff");go("done")
    L("space.err");h("48c7c0e4ffffff");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4883c450 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3");L("unsupported.early");h("48c7c0a1ffffff c3")
    L("decode");a.b.extend(old(123))
    return a.finish()
def run():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);neg=lambda l:(h("4885c0"),j("0f88",l));go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    # text,len, desc (shape ptr,size, grapheme ptr,size), desc_len, out ptr, cap.
    h("4881fe00040000");ja("early");h("4885f6");z("text.ok");h("4885ff");z("early");h("4889f8 4801f0");jb("early")
    L("text.ok");h("4885d2");z("early");h("4883f920");nz("early");h("488d4220 4839d0");jb("early")
    h("4981f9000c0000");ja("early");h("4d85c9");nz("out");h("4d85c0");nz("early");go("valid")
    L("out");h("4d85c0");z("early");h("4b8d0449 48c1e003 4c01c0");jb("early")
    # disjoint output and nonempty input and descriptor.
    h("4885f6");z("desc.overlap");h("4839f8");j("0f86","desc.overlap");h("4c8d1437 4d39d0");jb("early")
    L("desc.overlap");h("4839d0");j("0f86","valid");h("4c8d5220 4d39d0");jb("early")
    L("valid");h("53 4154 4155 4156 4157 4881ec00700100 4989fc 4989f5 4989d6 4d89c7 4c89cb")
    h("f3410f6f06 f30f7f0424 f3410f6f4610 f30f7f442410")
    h("488b0424 4885c0");z("bad");h("48817c2408"+imm(SHAPE_SIZE));nz("bad");h("4889c1 4805"+imm(SHAPE_SIZE));jb("bad")
    h("4885db");z("grapheme.table");h("4c39f8");j("0f86","grapheme.table");h("488d145b 48c1e203 4c01fa 4839d1");jb("bad")
    L("grapheme.table");h("488b442410 4885c0");z("bad");h("48817c2418"+imm(GRAPHEME_SIZE));nz("bad");h("4889c1 4805"+imm(GRAPHEME_SIZE));jb("bad")
    h("4885db");z("segment");h("4c39f8");j("0f86","segment");h("488d145b 48c1e203 4c01fa 4839d1");jb("bad")
    L("segment")
    # validate shape header even for empty input.
    h("488b0424 48b9"+b"PZBNG003".hex()+" 483908");nz("bad");h("817808"+imm(BASES));nz("bad");h("81780c"+imm(RECIPES));nz("bad")
    h("4c89e7 4c89ee 488b542410 488b4c2418 4c8d842400010000 41b901040000");call("segment.native");neg("done");h("ffc8 89442420 c744242400000000 c744242800000000 c744242c01000000")
    L("loop");h("8b442424 3b442420");j("0f83","finish")
    h("8b94c400010000 89542430 8b8cc408010000 894c2434 29d1 894c2438")
    h("498d3c14 89ce 488b1424 8b4c242c 4c8d842400230000 41b903000000");call("unit.native");neg("done");h("8944243c")
    h("31d2")
    L("emit");h("3b54243c");j("0f83","next")
    h("8b442428 8d0440 488d84c400400000 89d1 48c1e104 488db40c00230000 f30f6f06 f30f7f00 8b4c2430 894810 8b4c2434 894814 ff442428 ffc2");go("emit")
    # Word-initial prebase forms after admitted singleton punctuation,
    # numerals and symbols. For multi-scalar Bengali clusters retain medial.
    L("next");h("c744242c00000000 8b842400230000 3d"+imm(FALLBACK_START));j("0f83","initial");h("8b442430 498d3c04 8b742438");call("decode.next");neg("done")
    h("4889c2 48c1ea20 3b542438");nz("advance")
    h("3d80090000");jb("initial");h("3d000a0000");j("0f83","initial")
    h("3de6090000");jb("advance");h("3def090000");j("0f86","initial")
    h("3df2090000");jb("advance");h("3dfd090000");ja("advance")
    L("initial");h("c744242c01000000")
    L("advance");h("ff442424");go("loop")
    L("finish");h("8b442428 83f802");jb("copy")
    # Apply extracted pair x-advance only within adjacent fallback glyphs.
    # Scratch records only; count queries and failures never copy partial output.
    h("488d942400400000 488b3424 4881c6"+imm(KERN_OFFSET)+" 8b4c2428 ffc9")
    L("kern.loop");h("8b02 2d"+imm(FALLBACK_START)+" 3d"+imm(FALLBACK_COUNT));j("0f83","kern.next")
    h("8b7a18 81ef"+imm(FALLBACK_START)+" 81ff"+imm(FALLBACK_COUNT));j("0f83","kern.next")
    h("69c0"+imm(FALLBACK_COUNT)+" 01f8 4531c0 41b9"+imm(KERN_COUNT))
    L("kern.search");h("4539c8");j("0f83","kern.next")
    h("478d1408 41d1ea 468b1c96 4489df 81e7ffffff00 39c7");z("kern.found");ja("kern.upper")
    h("458d4201");go("kern.search")
    L("kern.upper");h("4589d1");go("kern.search")
    L("kern.found");h("41c1fb18 44015a04")
    L("kern.next");h("4883c218 ffc9");nz("kern.loop")
    L("copy");h("8b442428 4885db");z("done");h("4839d8");ja("space.err");h("8d0c40 488db42400400000 4c89ff fc f348a5");go("done")
    L("space.err");h("48c7c0e4ffffff");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4881c400700100 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("segment.native");a.b.extend(old(135))
    L("unit.native");a.b.extend(unit());L("decode.next");a.b.extend(old(123))
    return a.finish()
def raster():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);neg=lambda l:(h("4885c0"),j("0f88",l));go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    # dst,count, descriptor ptr, desc size, run records, record count.
    h("4885ff");z("early");h("4885d2");z("early");h("4883f930");nz("early");h("488d4230 4839d0");jb("early")
    h("4981f9000c0000");ja("early");h("4d85c9");z("valid");h("4d85c0");z("early")
    L("valid");h("53 4154 4155 4156 4157 4881ecb0000000 4989fc 4889f3 4d89c5 4d89cf 4889d6 4889e7 b906000000 fc f348a5")
    h("8b0424 85c0");z("bad");h("3d00040000");ja("bad");h("8b442404 85c0");z("bad");h("3d00040000");ja("bad")
    h("0faf0424 4839d8");nz("bad");h("498d0484 4c39e0");jb("bad");h("4889842490000000")
    h("8b442408 3b0424");j("0f83","bad");h("8b44240c 3b442404");j("0f83","bad")
    h("f7442410000000ff");nz("bad");h("817c241400010000");ja("bad");h("488b442428 4885c0");nz("bad")
    h("4c8b742418 4d85f6");z("bad");h("48817c2420"+imm(MASK_SIZE));nz("bad")
    h("4c89f0 4805"+imm(MASK_SIZE));jb("bad");h("4c39e0");j("0f86","atlas.distinct");h("4c3bb42490000000");jb("bad")
    L("atlas.distinct");h("48b8"+b"PZBMA032".hex()+" 493906");nz("bad");h("41817e08"+imm(GLYPHS));nz("bad");h("41837e0c20");nz("bad")
    h("4d85ff");z("empty");h("4b8d047f 48c1e003 4c01e8");jb("bad");h("4c39e0");j("0f86","run.distinct");h("4c3bac2490000000");jb("bad")
    L("run.distinct");h("c744247c00000000")
    L("restart");h("48c744247000000000 c744247800000000")
    L("loop");h("8b442478 4c39f8");j("0f83","pass.end")
    h("8d0440 498d44c500 4889842480000000")
    h("8b08 81f9"+imm(GLYPHS));j("0f83","bad");h("8b5004 81fa00100000");ja("bad")
    for off in (8,12):
        h("8b48"+f"{off:02x}"+" 81f900f0ffff");j("0f8c","bad");h("81f900100000");j("0f8f","bad")
    h("8b08 48c1e104 498d4c0e10 48898c2488000000")
    h("8b11 81fa"+imm(16+GLYPHS*16));jb("bad");h("8b710c 89d0 01f0");jb("bad");h("3d"+imm(MASK_SIZE));ja("bad")
    h("0fb74104 0fb75106 89c7 0fafc2 39f0");nz("bad")
    h("85ff");z("mask.empty");h("85d2");z("bad");h("81ff00040000");ja("bad");h("81fa00040000");ja("bad")
    h("897c2450 89542454 8b0424 89442440 8b442404 89442444 8b442410 89442458 8b442414 8944245c")
    h("8b01 4c01f0 4889442460 89f0 4889442468")
    # scale pen+xoff, then add origin and glyph bearing.
    h("488b842480000000 48634008 4803442470");call("scale")
    h("03442408 488b8c2488000000 0fbf5108 01d0");j("0f88","room");h("89442448 03442450 3b0424");ja("room")
    h("488b842480000000 4863400c");call("scale");h("f7d8 0344240c 488b8c2488000000 0fbf510a 01d0");j("0f88","room");h("8944244c 03442454 3b442404");ja("room")
    h("837c247c00");z("advance")
    h("4c89e7 4889de 488d542440");call("glyph");neg("done");go("advance")
    L("mask.empty");h("85d2");nz("bad");h("85f6");nz("bad")
    L("advance");h("488b842480000000 8b4004 4801442470 ff442478");go("loop")
    L("pass.end");h("837c247c00");nz("return.pen");h("c744247c01000000");go("restart")
    L("return.pen");h("488b442470");go("done")
    L("empty");h("31c0");go("done")
    L("room");h("48c7c0e4ffffff");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4881c4b0000000 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("scale");h("486bc020 4531c0 4885c0");j("0f89","scale.positive");h("48f7d8 41b801000000")
    L("scale.positive");h("4805f4010000 31d2 b9e8030000 48f7f1 4585c0");z("scale.done");h("48f7d8")
    L("scale.done");h("c3")
    L("glyph");a.b.extend(old(127))
    return a.finish()
def ctl(a):
    j=a.rel
    return tuple((lambda op:lambda l:j(op,l))(op) for op in ("0f84","0f85","0f87","0f82","0f86","0f83","e9"))
def document():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=ctl(a)
    # same SysV ABI as 139; LF creates nonrendering sentinel.
    h("4881fe00040000");ja("early");h("4885f6");z("text.ok");h("4885ff");z("early");h("4889f8 4801f0");jb("early")
    L("text.ok");h("4885d2");z("early");h("4883f920");nz("early");h("488d4220 4839d0");jb("early")
    h("4981f9000c0000");ja("early");h("4d85c9");nz("out");h("4d85c0");nz("early");go("valid")
    L("out");h("4d85c0");z("early");h("4b8d0449 48c1e003 4c01c0");jb("early")
    h("4885f6");z("desc.overlap");h("4839f8");jbe("desc.overlap");h("4c8d1437 4d39d0");jb("early")
    L("desc.overlap");h("4839d0");jbe("valid");h("4c8d5220 4d39d0");jb("early")
    L("valid");h("53 4154 4155 4156 4157 4881ec00300100 4989fc 4989f5 4989d6 4d89c7 4c89cb")
    h("f3410f6f06 f30f7f0424 f3410f6f4610 f30f7f442410")
    for po,lo,size in ((0,8,SHAPE_SIZE),(16,24,GRAPHEME_SIZE)):
        h("488b4424"+f"{po:02x}"+" 4885c0");z("bad");h("48817c24"+f"{lo:02x}"+imm(size));nz("bad")
        h("4889c1 4805"+imm(size));jb("bad");h("4885db");z("span."+str(po));h("4c39f8");jbe("span."+str(po))
        h("488d145b 48c1e203 4c01fa 4839d1");jb("bad")
        L("span."+str(po))
    # paragraph start 0x20, scan end 0x24, total glyphs 0x28, newly shaped count 0x2c
    h("c744242000000000 c744242800000000")
    L("paragraph");h("8b442420")
    L("scan");h("4c39e8");jae("shape");h("41803c040a");z("shape");h("ffc0");go("scan")
    L("shape");h("89442424 8b542420 498d3c14 89c6 29d6 4889e2 b920000000 8b442428 8d0440 4c8d84c400010000 41b9000c0000 442b4c2428")
    # cap=0 only possible for empty final paragraph; call count query in that case.
    h("4585c9");nz("invoke");h("4531c0")
    L("invoke");j("e8","native.shape");h("4885c0");j("0f88","done");h("8944242c 31d2")
    L("global");h("3b54242c");jae("global.done")
    h("8b442428 01d0 8d0440 488d84c400010000 8b4c2420 014810 014814 ffc2");go("global")
    L("global.done");h("8b44242c 01442428 8b442424 4c39e8");jae("finish")
    h("817c2428000c0000");jae("room");h("8b442428 8d0440 488d84c400010000 c700ffffffff c7400400000000 48c7400800000000 8b4c2424 894810 ffc1 894814 894c2420 ff442428");go("paragraph")
    L("finish");h("8b442428 4885db");z("done");h("4839d8");ja("room");h("8d0c40 488db42400010000 4c89ff fc f348a5");go("done")
    L("bad");h("48c7c0eaffffff");go("done");L("room");h("48c7c0e4ffffff")
    L("done");h("4881c400300100 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("native.shape");a.b.extend(run())
    return a.finish()
def word_wrap():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=ctl(a)
    # glyphs,count,text bytes,descriptor (map_ptr,width,map_bytes),out,cap
    h("4881fe000c0000");ja("early");h("4881fa00040000");ja("early");h("4885c9");z("early");h("488d4110 4839c8");jb("early")
    h("4989cb 8b410c 8d4a01 39c8");nz("early");h("498b03 4885c0");z("early");h("4801c8");jb("early")
    h("418b4b08 81f9c0030000");ja("early");h("4981f901080000");ja("early")
    h("4885f6");z("empty");h("4885ff");z("early");h("4885d2");z("early");h("4c8d1476 49c1e203 4901fa");jb("early");go("out")
    L("empty");h("4885d2");nz("early");h("4989fa")
    L("out");h("4d85c9");nz("out.present");h("4d85c0");nz("early");go("ok")
    L("out.present");h("4d85c0");z("early");h("4c89c8 48c1e004 4c01c0");jb("early")
    h("4885f6");z("desc.span");h("4839f8");jbe("desc.span");h("4d39d0");jb("early")
    L("desc.span");h("4c39d8");jbe("map.span");h("4d8d5310 4d39d0");jb("early")
    L("map.span");h("4d8b13 4c39d0");jbe("ok");h("4901d2 49ffc2 4d39d0");jb("early")
    L("ok");h("53 4154 4155 4156 4157 4881ec20810000 4989fc 4989f5 4989d6 4d89c7 4c89cb")
    # local u32: wrap,index,byte,row,pen,has cluster,stopcount,startidx,startbyte,endbyte,adv,gcount.
    h("890c24 31c0 4889442404 488944240c 4889442414 488944241c 4889442424 8944242c c7442434ffffffff 498b03 4889442438")
    # map values and terminal/start invariants.
    h("488b742438 42803c3602");nz("bad") # [rsi+r14] == 2
    h("4d85f6");z("map.done");h("803e00");nz("bad")
    h("31c0")
    L("map.loop");h("4c39f0");jae("map.done");h("803c0602");ja("bad");h("ffc0");go("map.loop")
    L("map.done")
    j("e8","emit")
    L("group");h("8b442404 4c39e8");jae("finish")
    h("8944241c 8d0440 498d34c4 8b4610 3b442408");nz("bad");h("89442420 8b4614 3b442420");jbe("bad");h("4c39f0");ja("bad")
    h("89442424 813effffffff");z("hard")
    h("c744242800000000 c744242c00000000")
    L("glyph");h("837c242c03");jae("bad");h("813e"+imm(GLYPHS));jae("bad")
    h("8b4604 3d00100000");ja("bad");h("01442428")
    for off in (8,12):
        h("8b46"+f"{off:02x}"+" 3d00f0ffff");j("0f8c","bad");h("3d00100000");j("0f8f","bad")
    h("ff44242c ff442404 4883c618 8b442404 4c39e8");jae("cluster.end")
    h("8b4610 3b442420");nz("cluster.end");h("8b4614 3b442424");nz("bad");go("glyph")
    L("cluster.end")
    # Ordinary cluster cannot consume an internal mandatory break.
    h("488b742438 8b442420 ffc0")
    L("mandatory.scan");h("3b442424");ja("mandatory.done");h("4c39f0");jae("mandatory.done")
    h("803c0602");z("bad");h("ffc0");go("mandatory.scan")
    L("mandatory.done");h("8b442410 03442428");j("e8","scale")
    h("837c240000");z("width");h("39442400");jae("width");h("837c241400");z("width")
    # Roll back to the last accepted legal boundary on this row, if any.
    h("8b442434 83f8ff");z("emergency")
    h("89c1 ffc1 894c2418 48c1e004 488d840400010000 8b08 894c2408 8b480c 894c2404");go("new.row")
    L("emergency");h("8b44241c 89442404")
    L("new.row");h("ff44240c c744241000000000 c744241400000000 c7442434ffffffff");j("e8","emit");go("group")
    L("width");h("3dc0030000");ja("room")
    h("8b442428 01442410 8b442424 89442408 c744241401000000");j("e8","emit")
    h("488b742438 8b442408 803c0601");nz("group");h("8b442418 ffc8 89442434");go("group")
    L("hard");h("837e0400");nz("bad");h("48837e0800");nz("bad");h("8b442420 ffc0 3b442424");nz("bad")
    h("488b4c2438 803c0102");nz("bad")
    h("ff442404 89442408 ff44240c c744241000000000 c744241400000000 c7442434ffffffff");j("e8","emit");go("group")
    L("finish");h("8b442408 4c39f0");nz("bad");h("8b442418 4885db");z("done");h("4839d8");ja("room")
    h("8d0c00 488db42400010000 4c89ff fc f348a5");go("done")
    L("scale");h("6bc020 05f4010000 31d2 b9e8030000 f7f1 c3")
    L("emit");h("8b442420 48c1e004 4c8d842408010000 4901c0 8b442410 418900 8b442414 41894004 8b442418")
    # scale pen without nested call; keep output address in r8
    h("6bc020 05f4010000 31d2 b9e8030000 f7f1 41894008 8b44240c 4189400c ff442420 c3")
    L("bad");h("48c7c0eaffffff");go("done");L("room");h("48c7c0e4ffffff")
    L("done");h("4881c420810000 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    return a.finish()
def action():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);jbe=lambda l:j("0f86",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    # state,size,action,shift,desc,desc_size. desc 9 u64: shape ptr/len,
    # grapheme ptr/len, insertion ptr/len, wrap width px (0..960), LB ptr/len.
    h("4885ff");z("early");h("4881fe20080000");nz("early");h("488d8720080000 4839f8");jb("early")
    h("4d85c0");z("early");h("4983f948");nz("early");h("4d8d5048 4d39c2");jb("early")
    h("4939fa");jbe("valid");h("4939c0");jb("early")
    L("valid");h("53 4154 4155 4156 4157 4881ec40b40100 4989fc 4189d5 4189ce")
    # descriptor snapshot at stack 0; state working copy at 0x100.
    h("4c89c6 4889e7 b909000000 fc f348a5")
    h("48817c2408"+imm(SHAPE_SIZE));nz("bad");h("48817c2418"+imm(GRAPHEME_SIZE));nz("bad")
    h("48817c2430c0030000");ja("bad");h("48817c2440"+imm(LB_SIZE));nz("bad")
    # nonempty table and insert spans disjoint from original state
    for off,lenoff,optional in ((0,8,False),(16,24,False),(32,40,True),(56,64,False)):
        h("488b4c24"+f"{lenoff:02x}")
        if optional:
            h("4881f900040000");ja("bad");h("4885c9");z("span."+str(off))
        h("488b4424"+f"{off:02x}"+" 4885c0");z("bad");h("4801c1");jb("bad");h("4c39e1");jbe("span."+str(off));h("498d942420080000 4839d0");jb("bad")
        L("span."+str(off))
    h("4c89e6 488dbc2400010000 b904010000 fc f348a5")
    h("488dbc2400010000 be20080000 4489ea 4489f1 4c8d442410 41b920000000");call("edit");h("4885c0");j("0f88","done")
    # Document shape then wrap: stops 0x13000 .. 0x1b010.
    h("488dbc2420010000 8bb42400010000 4889e2 b920000000 4c8d842400100000 41b9000c0000");call("shape");h("4885c0");j("0f88","done")
    # Save glyph count; produce exact line map in disjoint 1025-byte span.
    h("4889442460 488dbc2420010000 8bb42400010000 488b542438 488b4c2440 4c8d842420b00100 41b901040000");call("breaks");h("4885c0");j("0f88","done")
    h("8944245c 488d842420b00100 4889442450 8b442430 89442458")
    h("488dbc2400100000 488b742460 8b942400010000 488d4c2450 4c8d842400300100 41b901080000");call("layout");h("4885c0");j("0f88","done")
    h("488db42400010000 4c89e7 b904010000 fc f348a5 31c0");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4881c440b40100 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("edit");a.b.extend((ROOT/"r30cb/fixtures/136.bin").read_bytes());L("shape");a.b.extend(document());L("breaks");a.b.extend((ROOT/"r30cn/fixtures/167.bin").read_bytes());L("layout");a.b.extend(word_wrap())
    return a.finish()


def keysym():
    import json
    data=json.loads((HERE/"font.json").read_text())
    cps=sorted({cp for cp in data["fallback_scalars"] if cp>=128}|{ord(k[1]) for k in data["canonical_pairs"]})
    a=Image();h,L,j=a.h,a.label,a.rel
    h("f7c6ec000000");j("0f85","legacy")
    for cp in cps:
        h("81ff"+imm(0x1000000|cp));j("0f84","u."+str(cp))
        if cp<=255:h("81ff"+imm(cp));j("0f84","u."+str(cp))
    j("e9","legacy")
    for cp in cps:
        raw=chr(cp).encode();packed=6|(len(raw)<<16)|(int.from_bytes(raw,"little")<<32)
        L("u."+str(cp));h("48b8"+struct.pack("<Q",packed).hex()+" c3")
    L("legacy");a.b.extend((ROOT/"r30co/fixtures/176.bin").read_bytes())
    return a.finish()
LB_SIZE=29656
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((ROOT/"r30co/fixtures/mixed-layout.pzc").read_bytes())
    for i,name,pin in ((177,"fallback.pzb",SHAPE_PIN),(178,"fallback.pzm",MASK_PIN)):
        data=(HERE/"fixtures"/name).read_bytes();assert sha(data).hex()==pin
        (out/name).write_bytes(data);tab.append((i,1,data,16,1))
    for i,b in ((179,unit()),(180,run()),(181,document()),(182,raster()),(183,word_wrap()),(184,action()),(185,keysym())):
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/"fallback-layout.pzc").write_bytes(raw);print("catalog",len(raw),sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
