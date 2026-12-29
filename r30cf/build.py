"""Literal x86-64 document layout, viewport and clipped blit; external fixups."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN="cecb4709d59572b918abd876389b384614945e9344071a5ec3652a743e2003fa"
SHAPE_SIZE=348008;GRAPHEME_SIZE=15656
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,52,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from("<6I",raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b"".join(b for _,_,b,_,_ in tab)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(tab),len(data),0)+b"".join(struct.pack("<6I",k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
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
    L("native.shape");a.b.extend((ROOT/"r30cc/fixtures/139.bin").read_bytes())
    return a.finish()
def wrap():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=ctl(a)
    # glyphs,count,text bytes,wrap px (0 no wrap),out,cap
    h("4881fe000c0000");ja("early");h("4881fa00040000");ja("early");h("4881f9c0030000");ja("early");h("4981f901080000");ja("early")
    h("4885f6");z("empty");h("4885ff");z("early");h("4885d2");z("early");h("4c8d1476 49c1e203 4901fa");jb("early");go("out")
    L("empty");h("4885d2");nz("early");h("4989fa")
    L("out");h("4d85c9");nz("out.present");h("4d85c0");nz("early");go("ok")
    L("out.present");h("4d85c0");z("early");h("4d89cb 49c1e304 4d01c3");jb("early")
    h("4885f6");z("ok");h("4939fb");jbe("ok");h("4d39d0");jb("early")
    L("ok");h("53 4154 4155 4156 4157 4881ec20810000 4989fc 4989f5 4989d6 4d89c7 4c89cb")
    # local u32: wrap,index,byte,row,pen,has cluster,stopcount,startidx,startbyte,endbyte,adv,gcount.
    h("890c24 31c0 4889442404 488944240c 4889442414 488944241c 4889442424 8944242c")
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
    L("cluster.end");h("8b442410 03442428");j("e8","scale")
    h("837c240000");z("width");h("39442400");jae("width");h("837c241400");z("width")
    # wrap before cluster. New stop uses previous byte and start glyph index.
    h("ff44240c c744241000000000 c744241400000000 8b442404 89442430 8b44241c 89442404");j("e8","emit")
    h("8b442430 89442404 8b442428");j("e8","scale")
    L("width");h("3dc0030000");ja("room")
    h("8b442428 01442410 8b442424 89442408 c744241401000000");j("e8","emit");go("group")
    L("hard");h("837e0400");nz("bad");h("48837e0800");nz("bad");h("8b442420 ffc0 3b442424");nz("bad")
    h("ff442404 89442408 ff44240c c744241000000000 c744241400000000");j("e8","emit");go("group")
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
def validate(a):
    h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=ctl(a)
    # validated stops: byte,row,x,glyph index; rdi,rsi preserved, eax=max x.
    L("validate");h("4885ff");z("invalid");h("4885f6");z("invalid");h("4881fe01080000");ja("invalid")
    h("4889f0 48c1e004 4801f8");jb("invalid");h("48833f00");nz("invalid");h("48837f0800");nz("invalid")
    h("31c0 4531c0 4531c9 4531d2 4531db b901000000")
    # prev byte r8d, row r9d, x r10d, glyph r11d, max x eax.
    L("v.loop");h("4839f1");jae("v.done");h("4889ca 48c1e204 4801fa")
    h("813a00040000");ja("invalid");h("817a0400040000");ja("invalid");h("817a08c0030000");ja("invalid");h("817a0c000c0000");ja("invalid")
    h("44394a04");z("same.row")
    h("4183c101 44394a04");nz("invalid");h("837a0800");nz("invalid")
    # new row duplicate (soft) or byte +1 / glyph +1 hard break
    h("443902");nz("hard.row");h("44395a0c");nz("invalid")
    # Soft-boundary duplicate must follow a same-row cluster, not a line start.
    h("4883f901");z("invalid");h("50 8b42f4 3b42e4 58");nz("invalid")
    go("v.update")
    L("hard.row");h("41ffc0 443902");nz("invalid");h("41ffc3 44395a0c");nz("invalid");go("v.update")
    L("same.row");h("443902");jbe("invalid");h("44395208");jb("invalid");h("44395a0c");jbe("invalid")
    # glyph increment 1..3 per cluster
    h("4183c303 44395a0c");ja("invalid")
    L("v.update");h("448b02 448b4a04 448b5208 448b5a0c 4439d0 410f42c2 48ffc1");go("v.loop")
    L("v.done");h("c3");L("invalid");h("48c7c0eaffffff c3")
def hit():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=ctl(a)
    # stops,count,scrollX,scrollY, signed view x,y; result stop index
    h("4881faC0030000");ja("bad");h("4881f940000100");ja("bad") # scrollY <=65600
    h("4981f80000ffff");j("0f8c","bad");h("4981f800000100");j("0f8f","bad")
    h("4981f90000ffff");j("0f8c","bad");h("4981f900000100");j("0f8f","bad")
    h("52 51 4150 4151 4883ec08");j("e8","validate");h("4883c408 4159 4158 59 5a 4885c0");j("0f88","return")
    h("4901d0 4901c9 4d85c9");j("0f89","y.ok");h("4531c9")
    L("y.ok");h("49c1e906 4889f0 48c1e004 8b4407f4 4939c1 4c0f47c8")
    # scan requested row; negative x selects first, otherwise nearest/later tie.
    h("31c9 41baffffff7f 4531db")
    L("loop");h("4839f1");jae("best");h("4889c8 48c1e004 4801f8 44394804");jb("next");ja("best")
    h("4d85c0");j("0f88","first");h("4489c2 2b5008");j("0f89","distance");h("f7da")
    L("distance");h("4439d2");ja("next");h("4189d2 4189cb")
    L("next");h("48ffc1");go("loop")
    L("first");h("89c8");go("return")
    L("best");h("4489d8");go("return")
    L("bad");h("48c7c0eaffffff");L("return");h("c3")
    validate(a);return a.finish()
def reveal():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=ctl(a)
    # stops,count,index,scrollX,scrollY,packed viewport W|H<<32; output scroll packed.
    h("4839f2");jae("bad");h("4881f9c0030000");ja("bad");h("4981f840000100");ja("bad")
    h("4585c9");z("bad");h("4181f900040000");ja("bad")
    h("4c89c8 48c1e820 83f840");jb("bad");h("3d00040000");ja("bad")
    h("52 51 4150 4151 4883ec08");j("e8","validate");h("4883c408 4159 4158 59 5a 4885c0");j("0f88","return")
    # Preserve width/height in r9 and use r10/r11 for max scroll.
    h("ffc0 4429c8");j("0f89","max.x");h("31c0")
    L("max.x");h("4189c2 4889f0 48c1e004 8b4407f4 ffc0 c1e006 4c89ce 48c1ee20 29f0");j("0f89","max.y");h("31c0")
    L("max.y");h("4189c3 48c1e204 4801fa 8b4208 39c1");jbe("x.right");h("89c1");go("x.clamp")
    L("x.right");h("89c7 29cf 4439cf");jb("x.clamp");h("4429c8 ffc0 89c1")
    L("x.clamp");h("4439d1 410f47ca")
    h("8b4204 c1e006 4139c0");jbe("y.bottom");h("4189c0");go("y.clamp")
    L("y.bottom");h("83c040 89c7 4429c7 39f7");jbe("y.clamp");h("29f0 4189c0")
    L("y.clamp");h("4539d8 450f47c3 4c89c0 48c1e020 4809c8");go("return")
    L("bad");h("48c7c0eaffffff");L("return");h("c3")
    validate(a);return a.finish()
def blit():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=ctl(a)
    # dst,pixels,src,pixels,desc,size. desc 40B: DW,DH,SW,SH,dx,dy,clip x0,y0,x1,y1
    h("4885ff");z("early");h("4885d2");z("early");h("4d85c0");z("early");h("4983f928");nz("early")
    h("498d4028 4c39c0");jb("early")
    h("53 4154 4155 4156 4157 4883ec60 4989fc 4989f5 4989d6 4989cf")
    h("4c89c6 4889e7 b905000000 fc f348a5")
    for off in (0,4,8,12):
        h("8b4424"+f"{off:02x}"+" 85c0");z("bad");h("3d00040000");ja("bad")
    h("8b0424 0faf442404 4c39e8");nz("bad");h("498d0484 4c39e0");jb("bad");h("4889442428")
    h("8b442408 0faf44240c 4c39f8");nz("bad");h("498d0486 4c39f0");jb("bad")
    h("4c39e0");jbe("disjoint");h("4c3b742428");jb("bad")
    L("disjoint")
    for lo,hi,dim in ((24,32,0),(28,36,4)):
        h("8b4424"+f"{lo:02x}"+" 3b4424"+f"{hi:02x}");ja("bad")
        h("8b4424"+f"{hi:02x}"+" 3b4424"+f"{dim:02x}");ja("bad")
    # intersection coordinates: max(dx,clip x0), min(dx+SW,clip x1), same y, signed i64
    for pos,sz,lo,hi,outlo,outhi in ((16,8,24,32,48,52),(20,12,28,36,56,60)):
        h("48634424"+f"{pos:02x}"+" 8b4c24"+f"{sz:02x}"+" 4801c1")
        h("8b5424"+f"{lo:02x}"+" 4839d0 480f4cc2 8b5424"+f"{hi:02x}"+" 4839d1 480f4fca")
        h("4839c1");j("0f8e","empty");h("894424"+f"{outlo:02x}"+" 894c24"+f"{outhi:02x}")
    # row width in ebx, row count r15d; src and dst address offsets
    h("8b5c2434 2b5c2430 448b7c243c 442b7c2438")
    h("8b442438 0faf0424 03442430 498d3c84 8b442438 2b442414 0faf442408 03442430 2b442410 498d3486")
    # row skips bytes: 4*(stride-width)
    h("8b442400 29d8 448d148500000000 8b442408 29d8 448d0c8500000000")
    h("4489f8 0fafc3 4989c5")
    L("row");h("89d9 fc f3a5 4c01d7 4c01ce 41ffcf");nz("row");h("4c89e8");go("done")
    L("empty");h("31c0");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4883c460 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((ROOT/"r30ce/fixtures/shaped-edit.pzc").read_bytes())
    for i,b in ((147,document()),(148,wrap()),(149,hit()),(150,reveal()),(151,blit())):
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/"multiline.pzc").write_bytes(raw);print("catalog",len(raw),sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
