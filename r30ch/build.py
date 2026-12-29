"""Literal x86-64 Unicode line-break lookup/opportunity and preferred wrap."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
from ucd_data import asset
sha=lambda b:hashlib.sha256(b).digest()
PIN="ea169111cfe87e25d71961fbe27e22e2894b6454950fbaa145ab99439c892203"
SIZE=28472;COUNT=3557
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,59,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from("<6I",raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b"".join(b for _,_,b,_,_ in tab)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(tab),len(data),0)+b"".join(struct.pack("<6I",k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def ctl(a):
    return tuple((lambda op:lambda l:a.rel(op,l))(op) for op in ("0f84","0f85","0f87","0f82","0f86","0f83","e9"))
def property_code():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=ctl(a)
    # asset pointer, length, scalar -> raw LB id | reserved extended-pictographic bit 6
    h("4885ff");z("bad");h("4881fe"+imm(SIZE));nz("bad");h("4889f8 4801f0");jb("bad")
    h("48b8"+b"PZLB151\0".hex()+" 483907");nz("bad");h("817f08"+imm(COUNT));nz("bad");h("837f0c00");nz("bad");h("837f1000");nz("bad")
    h("81faffff1000");ja("bad");h("81fa00d80000");jb("valid");h("81faffdf0000");jbe("bad")
    L("valid");h("4531c0 41b9"+imm(COUNT))
    L("loop");h("4539c8");jae("finish");h("438d0408 d1e8 8b4cc710 39d1");ja("upper")
    h("448d4001");go("loop");L("upper");h("4189c1");go("loop")
    L("finish");h("4585c0");z("bad");h("418d40ff 8b44c714 83f86f");ja("bad");h("89c1 83e13f 83f92f");ja("bad");h("c3")
    L("bad");h("48c7c0eaffffff c3")
    return a.finish()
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
    h("4889e7 31c0 b98a000000 fc f348ab c70424ffffffff")
    L("loop");h("8b442418 4c39e8");jae("finish")
    h("498d3c04 4c89ee 4829c6");j("e8","decode");h("4885c0");j("0f88","done")
    h("89c2 48c1e820 8944241c 4c89f7 be"+imm(SIZE));j("e8","property");h("4885c0");j("0f88","done")
    h("89c2 83e23f 83fa10");ja("unsupported");h("89542410 89542414 83e040 89442428 c744242000000000")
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
    # LB11/12/12a/18, LB23/25/28: effective classes, then RI/emoji.
    h("8b442404 8b542414 83f808");z("no");h("83fa08");z("no");h("83f809");z("no");h("83fa09");nz("after.space");h("83f806");nz("no")
    L("after.space");h("83f806");z("yes");h("83f802");ja("ri");h("83fa02");jbe("no")
    L("ri");h("83f80e");nz("emoji");h("83fa0e");nz("emoji");h("f744240801000000");nz("no")
    L("emoji");h("83fa10");nz("yes");h("83f80f");z("no");h("837c242400");nz("no")
    L("yes");h("b801000000");go("write.flag");L("mandatory");h("b802000000");go("write.flag");L("no");h("31c0")
    L("write.flag");h("8b542418 88441440")
    # Update RI count ignoring attached CM/ZWJ; ZW flag survives spaces only.
    h("837c242000");nz("ri.done");h("837c24140e");nz("ri.clear");h("ff442408");go("ri.done")
    L("ri.clear");h("c744240800000000")
    L("ri.done");h("8b442410 83f807");nz("zw.space");h("c744240c01000000");go("update")
    L("zw.space");h("83f806");z("update");h("c744240c00000000")
    L("update");h("890424 8b442414 89442404 8b442428 89442424 8b44241c 01442418");go("loop")
    L("finish");h("42c6442c4002 4d8d4501 4c89c0 4885db");z("done");h("4839d8");ja("room")
    h("4c89c1 488d742440 4c89ff fc f3a4");go("done")
    L("unsupported");h("48c7c0a1ffffff");go("done");L("room");h("48c7c0e4ffffff");go("done")
    L("done");h("4881c450040000 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("property");a.b.extend(property_code());L("decode");a.b.extend((ROOT/"r30c/fixtures/123.bin").read_bytes())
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
    L("glyph");h("837c242c03");jae("bad");h("813ea7020000");jae("bad")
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
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((ROOT/"r30cg/fixtures/multiline-edit.pzc").read_bytes())
    data=asset();assert len(data)==SIZE and sha(data).hex()=="86dcd520a16083220c988940b325fd0c44f996c38c8a52a904412c4901cfa448"
    (out/"line-break.pzl").write_bytes(data);tab.append((154,1,data,16,1))
    for i,b in ((155,property_code()),(156,breaks()),(157,word_wrap())):
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/"word-layout.pzc").write_bytes(raw);print("catalog",len(raw),sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
