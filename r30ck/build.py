"""Literal x86-64 expanded line opportunities."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN="554f5742309ed6ac9005accb0d4f7444e7d48a49a71f479b704343470cb8700a"
SIZE=28472;SHAPE_SIZE=348008;GRAPHEME_SIZE=15656;MASK_SIZE=292257;LB_SIZE=SIZE
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,64,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from("<6I",raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b"".join(b for _,_,b,_,_ in tab)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(tab),len(data),0)+b"".join(struct.pack("<6I",k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
PROFILE_MASK=sum(1<<i for i in (0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,21,22,23,24,25,26,28,29,30,31,32,34,35,36,37,47))
def ctl(a):
    return tuple((lambda op:lambda l:a.rel(op,l))(op) for op in ("0f84","0f85","0f87","0f82","0f86","0f83","e9"))
def breaks():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=ctl(a)
    # text,len,asset,size,out,capacity. Returns len+1 break map bytes.
    h("4881fe00040000");ja("early");h("4885f6");z("text.ok");h("4885ff");z("early");h("4889f8 4801f0");jb("early")
    L("text.ok");h("4885d2");z("early");h("4881f9"+imm(SIZE));nz("early");h("4889d0 4801c8");jb("early")
    h("4981f901040000");ja("early");h("4d85c9");nz("write");h("4d85c0");nz("early");go("valid")
    L("write");h("4d85c0");z("early");h("4b8d0408 4c39c0");jb("early")
    h("4885f6");z("asset.span");h("4839f8");jbe("asset.span");h("4c8d1437 4d39d0");jb("early")
    L("asset.span");h("4839d0");jbe("valid");h("4c8d140a 4d39d0");jb("early")
    L("valid");h("53 4154 4155 4156 4157 4881ec50040000 4989fc 4989f5 4989d6 4d89c7 4c89cb")
    # validate header even for empty input
    h("4c89f7 be"+imm(SIZE)+" 31d2");j("e8","property");h("4885c0");j("0f88","done")
    # stack prev raw=255, eff=0, RI count=0, ZW SP* flag=0, cur raw/eff,
    # byte offset=0, utf8 size, attached, prev EP, cur EP, private map at 0x40.
    h("4889e7 31c0 b98a000000 fc f348ab c70424ffffffff c744242cffffffff c7442430ffffffff")
    L("loop");h("8b442418 4c39e8");jae("finish")
    h("498d3c04 4c89ee 4829c6");j("e8","decode");h("4885c0");j("0f88","done")
    h("89c2 48c1e820 8944241c 4c89f7 be"+imm(SIZE));j("e8","property");h("4885c0");j("0f88","done")
    # Raw class membership, then LB1 AI/XX -> AL, CJ -> NS.
    h("89c1 89c2 83e23f 48b8"+struct.pack("<Q",PROFILE_MASK).hex()+" 480fa3d0");j("0f83","unsupported")
    h("89c8 83fa11");z("resolve.al");h("83fa2f");z("resolve.al");h("83fa19");nz("class.ok");h("ba25000000");go("class.ok")
    L("resolve.al");h("31d2")
    L("class.ok");h("89542410 89542414 83e040 89442428 c744242000000000")
    # Resolve CM/ZWJ per LB9/LB10 independently of earlier break precedence.
    h("83fa04");z("comb");h("83fa05");nz("resolved")
    L("comb");h("8b0424 83f8ff");z("comb.al");h("83f806");z("comb.al");h("83f807");z("comb.al");h("83f80a");jb("attach");h("83f80d");jbe("comb.al")
    L("attach");h("8b442404 89442414 8b442424 89442428 c744242001000000");go("resolved")
    L("comb.al");h("c744241400000000 c744242800000000")
    L("resolved")
    h("833c24ff");z("no")
    # LB4-8a (raw classes): hard breaks, before spaces/ZW, ZW SP*, raw ZWJ
    h("8b0424 83f80b");nz("prev.hard");h("837c24100c");z("no")
    L("prev.hard");h("83f80a");jb("cur.hard");h("83f80d");jbe("mandatory")
    L("cur.hard");h("8b542410 83fa0a");jb("space");h("83fa0d");jbe("no")
    L("space");h("83fa06");z("no");h("83fa07");z("no")
    h("837c240c00");nz("yes");h("83f805");z("no");h("837c242000");nz("no")
    # LB11/12/12a, LB13, LB16/17, LB18, LB20, LB21/21a,
    # LB22, LB23, LB25 (HY x NU), LB26, LB28.
    h("8b442404 8b542414 83f808");z("no");h("83fa08");z("no");h("83f809");z("no")
    h("83fa09");nz("close");h("83f806");z("close");h("83f816");z("close");h("83f81f");nz("no")
    L("close");h("83fa1a");z("no");h("83fa1c");z("no")
    h("837c24301a");nz("b2");h("83fa25");z("no")
    L("b2");h("837c243015");nz("sp");h("83fa15");z("no")
    L("sp");h("83f806");z("yes")
    h("83f818");z("yes");h("83fa18");z("yes")
    h("83fa16");z("no");h("83fa1f");z("no");h("83fa25");z("no");h("83f817");z("no")
    h("837c242c01");nz("in");h("83f81f");z("no");h("83f816");z("no")
    L("in");h("83fa20");z("no")
    h("83f81f");nz("alpha");h("83fa02");z("no")
    L("alpha");h("83f802");ja("hangul");h("83fa02");jbe("no")
    L("hangul");h("83f822");nz("hangul.v");h("83fa22");z("no");h("83fa24");z("no");h("83fa1d");z("no");h("83fa1e");z("no");go("ri")
    L("hangul.v");h("83f824");z("hangul.v.check");h("83f81d");nz("hangul.t")
    L("hangul.v.check");h("83fa24");z("no");h("83fa23");z("no");go("ri")
    L("hangul.t");h("83f823");z("hangul.t.check");h("83f81e");nz("ri")
    L("hangul.t.check");h("83fa23");z("no")
    L("ri");h("83f80e");nz("emoji");h("83fa0e");nz("emoji");h("f744240801000000");nz("no")
    L("emoji");h("83fa10");nz("yes");h("83f80f");z("no");h("837c242400");nz("no")
    L("yes");h("b801000000");go("write.flag");L("mandatory");h("b802000000");go("write.flag");L("no");h("31c0")
    L("write.flag");h("8b542418 88441440")
    # Update RI count ignoring attached CM/ZWJ; ZW flag survives spaces only.
    h("837c242000");nz("ri.done");h("8b442404 8944242c 837c24140e");nz("ri.clear");h("ff442408");go("ri.done")
    L("ri.clear");h("c744240800000000")
    L("ri.done");h("8b442414 83f806");z("last.done");h("89442430");L("last.done");h("8b442410 83f807");nz("zw.space");h("c744240c01000000");go("update")
    L("zw.space");h("83f806");z("update");h("c744240c00000000")
    L("update");h("890424 8b442414 89442404 8b442428 89442424 8b44241c 01442418");go("loop")
    L("finish");h("42c6442c4002 4d8d4501 4c89c0 4885db");z("done");h("4839d8");ja("room")
    h("4c89c1 488d742440 4c89ff fc f3a4");go("done")
    L("unsupported");h("48c7c0a1ffffff");go("done");L("room");h("48c7c0e4ffffff");go("done")
    L("done");h("4881c450040000 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("property");a.b.extend((ROOT/"r30ch/fixtures/155.bin").read_bytes());L("decode");a.b.extend((ROOT/"r30c/fixtures/123.bin").read_bytes())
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
    out.mkdir(parents=True,exist_ok=True)
    tab=entries((ROOT/"r30cj/fixtures/word-edit.pzc").read_bytes())
    for i,b in [(159,breaks()),(160,action())]:
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/"line-expanded.pzc").write_bytes(raw);print("catalog",len(raw),sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
