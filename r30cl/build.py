"""Literal two-pass x86-64 extended line-breaking and Unicode property lookup."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
from ucd_data_ext import asset
sha=lambda b:hashlib.sha256(b).digest()
PIN="59cd967f3e4cff042d9cbcbe0bd8cc1153f2e8ee07b5ef35ad92345b51a31a36"
SIZE=29656;COUNT=3705;SHAPE_SIZE=348008;GRAPHEME_SIZE=15656;MASK_SIZE=292257;LB_SIZE=SIZE
PROFILE_MASK=sum(1<<i for i in range(48) if i not in (18,19,20,43,45,46))
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,66,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from("<6I",raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    return out
def catalog(tab):
    data=b"".join(b for _,_,b,_,_ in tab)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(tab),len(data),0)+b"".join(struct.pack("<6I",k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def property_code():
    # Exact predecessor lookup algorithm, widened property flag bound and new asset identity.
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);jbe=lambda l:j("0f86",l);jae=lambda l:j("0f83",l);go=lambda l:j("e9",l)
    h("4885ff");z("bad");h("4881fe"+imm(SIZE));nz("bad");h("4889f8 4801f0");jb("bad")
    h("48b8"+b"PZLX151\0".hex()+" 483907");nz("bad");h("817f08"+imm(COUNT));nz("bad");h("837f0c00");nz("bad");h("837f1000");nz("bad")
    h("81faffff1000");ja("bad");h("81fa00d80000");jb("valid");h("81faffdf0000");jbe("bad")
    L("valid");h("4531c0 41b9"+imm(COUNT))
    L("loop");h("4539c8");jae("finish");h("438d0408 d1e8 8b4cc710 39d1");ja("upper")
    h("448d4001");go("loop");L("upper");h("4189c1");go("loop")
    L("finish");h("4585c0");z("bad");h("418d40ff 8b44c714 3dff070000");ja("bad");h("89c1 83e13f 83f92f");ja("bad");h("c3")
    L("bad");h("48c7c0eaffffff c3");return a.finish()
def breaks():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);jbe=lambda l:j("0f86",l);jae=lambda l:j("0f83",l);go=lambda l:j("e9",l)
    # literal local access and comparator helpers, not an instruction compiler.
    def cmp(off,v):h("817c24"+f"{off:02x}"+imm(v))
    def eq(off,values,label):
        for v in values:cmp(off,v);z(label)
    def test(off,m):h("f74424"+f"{off:02x}"+imm(m))
    def load(off):h("8b4424"+f"{off:02x}")
    def store(off):h("894424"+f"{off:02x}")
    def put(off,v):h("c74424"+f"{off:02x}"+imm(v))
    hard=(10,11,12,13);al=(0,1);alnum=(0,1,2);hang=(29,30,34,35,36)
    # Identical pointer/length/overlap checks to earlier native profiles.
    h("4881fe00040000");ja("early");h("4885f6");z("text.ok");h("4885ff");z("early");h("4889f8 4801f0");jb("early")
    L("text.ok");h("4885d2");z("early");h("4881f9"+imm(SIZE));nz("early");h("4889d0 4801c8");jb("early")
    h("4981f901040000");ja("early");h("4d85c9");nz("write");h("4d85c0");nz("early");go("valid")
    L("write");h("4d85c0");z("early");h("4b8d0408 4c39c0");jb("early")
    h("4885f6");z("asset.span");h("4839f8");jbe("asset.span");h("4c8d1437 4d39d0");jb("early")
    L("asset.span");h("4839d0");jbe("valid");h("4c8d140a 4d39d0");jb("early")
    # 0xb000 local frame, map at 0x100, effective 1026*16 at 0x1000,
    # raw 1024*16 at 0x6000; explicit sentinel at both effective ends.
    L("valid");h("53 4154 4155 4156 4157 4881ec00b00000 4989fc 4989f5 4989d6 4d89c7 4c89cb")
    h("4c89f7 be"+imm(SIZE)+" 31d2");j("e8","property");h("4885c0");j("0f88","done")
    h("4889e7 31c0 b900160000 fc f348ab c7842400100000ff000000");put(12,255)
    L("decode.loop");h("8b0424 4c39e8");jae("decode.end")
    h("498d3c04 4c89ee 4829c6");j("e8","decode");h("4885c0");j("0f88","done")
    h("89c2 48c1e820");store(20);h("4c89f7 be"+imm(SIZE));j("e8","property");h("4885c0");j("0f88","done")
    store(16);h("89c1 89c2 83e23f 48b8"+struct.pack("<Q",PROFILE_MASK).hex()+" 480fa3d0");j("0f83","unsupported")
    h("83fa11");z("al");h("83fa2f");z("al");h("83fa19");z("ns");h("83fa2a");nz("raw.ok")
    h("f7c100040000");z("al");h("ba04000000");go("raw.ok")
    L("al");h("31d2");go("raw.ok");L("ns");h("ba25000000")
    L("raw.ok");h("89542420");put(80,0)
    h("83fa04");z("comb");h("83fa05");nz("new.eff")
    L("comb");eq(12,(255,6,7,*hard),"comb.al");put(80,1);go("raw.store")
    L("comb.al");h("31d2")
    L("new.eff");h("8b442408 ffc0 89442408 48c1e004 4c8d9c0400100000 418913")
    load(16);h("41894304 418b43f8 31c9")
    # effective flags: bit 0 number run, 1 optional trailing CL/CP,
    # bit 2 RI parity. Previous effective record is always present.
    h("83fa02");z("num.set");h("83fa21");z("num.extend");h("83fa2c");nz("num.close")
    L("num.extend");h("a901000000");nz("num.set");go("ri.flag")
    L("num.close");h("83fa1a");z("num.close.check");h("83fa1b");nz("ri.flag")
    L("num.close.check");h("a901000000");z("ri.flag");h("83c902");go("ri.flag")
    L("num.set");h("83c903")
    L("ri.flag");h("83fa0e");nz("flags.done");h("83e004 83f004 09c1")
    L("flags.done");h("41894b08");load(8);h("83fa06");nz("last.set");h("418b43fc")
    L("last.set");h("4189430c")
    L("raw.store");h("8b442404 48c1e004 4c8d940400600000")
    load(32);h("418902");store(12);load(8);h("41894204");load(0);h("41894208");load(80);h("4189420c")
    h("ff442404");load(20);h("01442400");go("decode.loop")
    L("decode.end");h("8b442408 ffc0 48c1e004 c7840400100000ff000000");put(28,0);put(88,255)
    L("break.loop");load(28);h("3b442404");jae("finish")
    h("48c1e004 4c8d940400600000 418b02");store(32);h("418b4204");store(36);h("418b4208");store(84);h("418b420c");store(80)
    load(36);h("48c1e004 4c8d9c0400100000 418b03");store(40);h("418b43f0");store(44)
    put(48,255);cmp(36,1);z("pp.done");h("418b43e0");store(48)
    L("pp.done");h("418b4310");store(52);h("418b4304");store(68);h("418b43f4");store(72);h("418b43f8");store(76)
    h("418b43fc 89c1 48c1e004 4c8d8c0400100000 418b01");store(56);h("418b4104");store(60);put(64,255);h("85c9");z("context.done");h("418b41f0");store(64)
    L("context.done")
    # raw precedence, mandatory and attached marks.
    cmp(88,255);z("no");cmp(88,11);nz("previous.hard");cmp(32,12);z("no")
    L("previous.hard");eq(88,hard,"mandatory");eq(32,(*hard,6,7),"no")
    cmp(56,7);nz("zwj");cmp(80,0);z("yes")
    L("zwj");cmp(88,5);z("no");cmp(80,0);nz("no")
    # LB11-13. Test-profile LB13 exception for NU before CL/CP/IS/SY.
    eq(44,(8,9),"no");cmp(40,8);z("no");cmp(40,9);nz("close");eq(44,(6,22,31),"close");go("no")
    L("close");cmp(40,28);z("no");cmp(44,2);z("op");eq(40,(26,27,33,44),"no")
    L("op");cmp(56,38);z("no")
    # LB15a/b initial and final quote context, before space default.
    cmp(56,41);nz("quote.final");test(60,256);z("quote.final");eq(64,(255,*hard,38,41,9,6,7),"no")
    L("quote.final");cmp(40,41);nz("cl.ns");test(68,512);z("cl.ns");eq(52,(255,6,9,8,26,41,27,28,33,44,*hard,7),"no")
    L("cl.ns");eq(56,(26,27),"cl.ns.check");go("b2")
    L("cl.ns.check");cmp(40,37);z("no")
    L("b2");cmp(56,21);nz("sp");cmp(40,21);z("no")
    L("sp");cmp(44,6);z("yes")
    cmp(44,41);z("no");cmp(40,41);z("no")
    cmp(44,24);z("yes");cmp(40,24);z("yes")
    eq(40,(22,31,37),"no");cmp(44,23);z("no")
    cmp(48,1);nz("sy.hl");eq(44,(31,22),"no")
    L("sy.hl");cmp(44,44);nz("in");cmp(40,1);z("no")
    L("in");cmp(40,32);z("no")
    eq(44,alnum,"alpha.check");go("pr.id")
    L("alpha.check");eq(40,alnum,"no")
    L("pr.id");cmp(44,40);nz("id.po");eq(40,(3,15,16,*hang),"no")
    L("id.po");cmp(40,39);nz("price.alpha");eq(44,(3,15,16,*hang),"no")
    L("price.alpha");eq(44,(39,40),"price.alpha.check");go("alpha.price")
    L("price.alpha.check");eq(40,al,"no")
    L("alpha.price");eq(40,(39,40),"alpha.price.check");go("price.num")
    L("alpha.price.check");eq(44,al,"no")
    L("price.num");eq(44,(39,40),"price.num.check");go("op.num")
    L("price.num.check");cmp(40,2);z("no");eq(40,(38,31),"price.next");go("op.num")
    L("price.next");cmp(52,2);z("no")
    L("op.num");eq(44,(38,31),"op.num.check");go("num.run")
    L("op.num.check");cmp(40,2);z("no")
    L("num.run");test(76,1);z("num.suffix");eq(40,(2,33,44,26,27),"no")
    L("num.suffix");test(76,2);z("hangul");eq(40,(39,40),"no")
    L("hangul");cmp(44,34);nz("hangul.v");eq(40,(34,36,29,30),"no");go("is.alpha")
    L("hangul.v");eq(44,(36,29),"hangul.v.check");go("hangul.t")
    L("hangul.v.check");eq(40,(36,35),"no");go("is.alpha")
    L("hangul.t");eq(44,(35,30),"hangul.t.check");go("is.alpha")
    L("hangul.t.check");cmp(40,35);z("no")
    L("is.alpha");cmp(44,33);nz("op.narrow");eq(40,al,"no")
    L("op.narrow");cmp(40,38);nz("cp.narrow");test(68,128);nz("cp.narrow");eq(44,alnum,"no")
    L("cp.narrow");cmp(44,27);nz("ri");test(72,128);nz("ri");eq(40,alnum,"no")
    L("ri");cmp(44,14);nz("emoji");cmp(40,14);nz("emoji");test(76,4);nz("no")
    L("emoji");cmp(40,16);nz("yes");cmp(44,15);z("no");test(72,64);nz("no")
    L("yes");h("b801000000");go("flag");L("mandatory");h("b802000000");go("flag");L("no");h("31c0")
    L("flag");h("8b542454 88841400010000");load(32);store(88);h("ff44241c");go("break.loop")
    L("finish");h("42c6842c0001000002 4d8d4501 4c89c0 4885db");z("done");h("4839d8");ja("room")
    h("4c89c1 488db42400010000 4c89ff fc f3a4");go("done")
    L("unsupported");h("48c7c0a1ffffff");go("done");L("room");h("48c7c0e4ffffff");go("done")
    L("done");h("4881c400b00000 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("property");a.b.extend(property_code());L("decode");a.b.extend((ROOT/"r30c/fixtures/123.bin").read_bytes())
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
    h("48817c2430c0030000");ja("bad");h("48817c2440"+imm(SIZE));nz("bad")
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
    L("edit");a.b.extend((ROOT/"r30cb/fixtures/136.bin").read_bytes());L("shape");a.b.extend((ROOT/"r30cf/fixtures/147.bin").read_bytes());L("breaks");a.b.extend(breaks());L("layout");a.b.extend((ROOT/"r30ch/fixtures/157.bin").read_bytes())
    return a.finish()


def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((ROOT/"r30ck/fixtures/line-expanded.pzc").read_bytes())
    b=asset();assert len(b)==SIZE;(out/"161.bin").write_bytes(b);tab.append((161,1,b,16,1));print(161,len(b),sha(b).hex())
    for i,b in [(162,property_code()),(163,breaks()),(164,action())]:
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/"context-layout.pzc").write_bytes(raw);print("catalog",len(raw),sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
