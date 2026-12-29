"""Literal x86-64 compiled-font rule application; external data layout only."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN="551510ef6f9164f47abba6f5fdfb7abc467691b64fd5e13144a1a295a7a45009"
SHAPE_PIN="9bd88065c6b436c4f41da8ed0688318cb8166e8c752107ada70a23929a6a5359"
MASK_PIN="64d0672fc116672149427083bddabcdc31902ee34c5cf931408db1f5b907eee6"
BASES,RECIPES,SHAPE_SIZE,MASK_SIZE,GLYPHS,GRAPHEME_SIZE=379,10780,348008,292257,679,15656
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,42,0)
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
    h("48b8"+b"PZBNG001".hex()+" 493906");nz("bad");h("41817e08"+imm(BASES));nz("bad");h("41817e0c"+imm(RECIPES));nz("bad")
    h("c744244400000000")
    L("decode.loop");h("4d85ed");z("parse");h("837c244407");j("0f83","unsupported")
    h("4c89e7 4c89ee");call("decode");neg("done");h("8b4c2444 89048c 48c1e820 4901c4 4929c5 ff442444");go("decode.loop")
    L("parse");h("8b0424 83f820");z("space");h("3d64090000");z("danda");h("3d65090000");z("double")
    h("2d80090000 83f87f");ja("unsupported");h("89c2");go("base.start")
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
    h("488b0424 48b9"+b"PZBNG001".hex()+" 483908");nz("bad");h("817808"+imm(BASES));nz("bad");h("81780c"+imm(RECIPES));nz("bad")
    h("4c89e7 4c89ee 488b542410 488b4c2418 4c8d842400010000 41b901040000");call("segment.native");neg("done");h("ffc8 89442420 c744242400000000 c744242800000000 c744242c01000000")
    L("loop");h("8b442424 3b442420");j("0f83","finish")
    h("8b94c400010000 89542430 8b8cc408010000 894c2434 29d1 894c2438")
    h("498d3c14 89ce 488b1424 8b4c242c 4c8d842400230000 41b903000000");call("unit.native");neg("done");h("8944243c")
    h("31d2")
    L("emit");h("3b54243c");j("0f83","next")
    h("8b442428 8d0440 488d84c400400000 89d1 48c1e104 488db40c00230000 f30f6f06 f30f7f00 8b4c2430 894810 8b4c2434 894814 ff442428 ffc2");go("emit")
    L("next");h("c744242c00000000 8b442430 8b4c2438 83f901");nz("danda");h("41803c0420");nz("advance");go("initial")
    L("danda");h("83f903");nz("advance");h("410fb71404 81fae0a50000");nz("advance");h("410fb6540402 83faa4");z("initial");h("83faa5");nz("advance")
    L("initial");h("c744242c01000000")
    L("advance");h("ff442424");go("loop")
    L("finish");h("8b442428 4885db");z("done");h("4839d8");ja("space.err");h("8d0c40 488db42400400000 4c89ff fc f348a5");go("done")
    L("space.err");h("48c7c0e4ffffff");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4881c400700100 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("segment.native");a.b.extend(old(135))
    L("unit.native");a.b.extend(unit())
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
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((ROOT/"r30cb/fixtures/grapheme.pzc").read_bytes())
    for i,name,pin in ((137,"bengali.pzb",SHAPE_PIN),(140,"bengali.pzm",MASK_PIN)):
        data=(HERE/"fixtures"/name).read_bytes();assert sha(data).hex()==pin
        (out/name).write_bytes(data);tab.append((i,1,data,16,1))
    for i,b in ((138,unit()),(139,run()),(141,raster())):
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0))
    tab.sort(key=lambda x:x[0]);raw=catalog(tab);(out/"bengali.pzc").write_bytes(raw);print("catalog",len(raw),sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
