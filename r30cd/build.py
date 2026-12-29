"""Direct literal x86-64 components; external layout/fixups only."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN="3af570d927fbe978b687dc2c946ed20c06f85b8e283d4aeda6c6f74e7ca4f207"
MAX_X=402653
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,47,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from("<6I",raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b"".join(b for _,_,b,_,_ in tab)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(tab),len(data),0)+b"".join(struct.pack("<6I",k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def control(a):
    j=a.rel
    return (lambda l:j("0f84",l),lambda l:j("0f85",l),lambda l:j("0f87",l),lambda l:j("0f82",l),lambda l:j("0f86",l),lambda l:j("0f83",l),lambda l:j("e9",l))
def layout():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=control(a)
    # rdi glyphs, rsi count, rdx text bytes, rcx out, r8 capacity
    h("4881fe000c0000");ja("early");h("4881fa00040000");ja("early")
    h("4981f801040000");ja("early")
    h("4885f6");z("empty.input");h("4885ff");z("early")
    h("4885d2");z("early");h("4c8d0c76 49c1e103 4901f9");jb("early");go("out.check")
    L("empty.input");h("4885d2");nz("early");h("4989f9")
    L("out.check");h("4d85c0");nz("have.out");h("4885c9");nz("early");go("valid")
    L("have.out");h("4885c9");z("early");h("4e8d14c500000000 4901ca");jb("early")
    h("4885f6");z("valid");h("4939fa");jbe("valid");h("4c39c9");jb("early")
    L("valid");h("53 4154 4155 4156 4157 4881ec10200000 4989d6 4989cf 4c89c3")
    h("4889f1 4889fe 4889e7 48c70700000000 4883c708 4531c0 4531c9 41bb01000000")
    L("group");h("4885c9");z("finish")
    h("448b6610 448b6e14 4539cc");nz("bad");h("4539e5");jbe("bad");h("4d39f5");ja("bad");h("4531d2")
    L("glyph");h("4183fa03");jae("bad")
    h("813ea7020000");jae("bad");h("8b4604 3d00100000");ja("bad");h("4101c0")
    for off in (8,12):
        h("8b46"+f"{off:02x}"+" 3d00f0ffff");j("0f8c","bad");h("3d00100000");j("0f8f","bad")
    h("41ffc2 4883c618 48ffc9");z("end.group")
    h("44396610");nz("end.group");h("44396e14");nz("bad");go("glyph")
    L("end.group");h("4589e9 416bc020 05f4010000 31d2 41bae8030000 41f7f2")
    h("44892f 894704 4883c708 41ffc3");go("group")
    L("finish");h("4d39f1");nz("bad");h("4489d8 4885db");z("done");h("4839d8");ja("room")
    h("4489d9 4889e6 4c89ff fc f348a5");go("done")
    L("room");h("48c7c0e4ffffff");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4881c410200000 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    return a.finish()
def validator(a):
    h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=control(a)
    # rdi,rsi preserved, other volatile regs permitted to change
    L("validate");h("4885ff");z("invalid");h("4885f6");z("invalid");h("4881fe01040000");ja("invalid")
    h("4c8d04f500000000 4901f8");jb("invalid");h("48833f00");nz("invalid")
    h("b901000000 4531c0 4531c9")
    L("v.loop");h("4839f1");jae("v.ok")
    h("8b04cf 4439c0");jbe("invalid");h("3d00040000");ja("invalid")
    h("8b54cf04 4439ca");jb("invalid");h("81fa"+imm(MAX_X));ja("invalid")
    h("4189c0 4189d1 48ffc1");go("v.loop")
    L("v.ok");h("31c0 c3")
    L("invalid");h("48c7c0eaffffff c3")
def hit():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=control(a)
    # x signed int64; nearest rounded boundary; equal distance chooses later
    h("52");j("e8","validate");h("5a 4885c0");j("0f88","return")
    h("4885d2");j("0f88","left");h("8b44f7fc 4839c2");jae("right")
    h("4531c9 41b8ffffff7f 31c9")
    L("loop");h("4839f1");jae("best");h("89d0 2b44cf04");j("0f89","abs");h("f7d8")
    L("abs");h("4439c0");ja("next");h("4189c0 448b0ccf")
    L("next");h("48ffc1");go("loop")
    L("best");h("4489c8");go("return")
    L("left");h("31c0");go("return")
    L("right");h("8b44f7f8")
    L("return");h("c3")
    validator(a);return a.finish()
def selection():
    a=Image();h,L,j=a.h,a.label,a.rel;z,nz,ja,jb,jbe,jae,go=control(a)
    # endpoints unsigned byte offsets; return packed minX | maxX<<32
    h("52 51 4883ec08");j("e8","validate");h("4883c408 59 5a 4885c0");j("0f88","return")
    h("4881fa00040000");ja("range");h("4881f900040000");ja("range")
    h("39ca");jbe("sorted");h("87d1")
    L("sorted");h("4531c0 41b9ffffffff 41baffffffff")
    L("loop");h("4939f0");jae("finish")
    h("428b04c7 39d0");nz("second");h("468b4cc704")
    L("second");h("39c8");nz("next");h("468b54c704")
    L("next");h("49ffc0");go("loop")
    L("finish");h("4183f9ff");z("range");h("4183faff");z("range")
    h("4c89d0 48c1e020 4c09c8");go("return")
    L("range");h("48c7c0deffffff")
    L("return");h("c3")
    validator(a);return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True)
    tab=entries((ROOT/"r30cc/fixtures/bengali.pzc").read_bytes())
    for i,b in ((142,layout()),(143,hit()),(144,selection())):
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/"visual.pzc").write_bytes(raw);print("catalog",len(raw),sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
