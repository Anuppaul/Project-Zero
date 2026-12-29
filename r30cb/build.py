"""Direct literal x86-64 grapheme primitives; offline asset and catalog packing."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
from ucd_data import asset
sha=lambda b:hashlib.sha256(b).digest()
PIN="fae98b66db556aad1095102b78c750921c73e51a3f496ad514a9fe64e063be3b"
DATA_PIN="85969457f32484da81ba8f9d4f9dec829f992045b26cef1c3476775080248249"
COUNT,SIZE=1955,15656
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,38,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from("<6I",raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b"".join(b for _,_,b,_,_ in tab)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(tab),len(data),0)+b"".join(struct.pack("<6I",k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def old(i):return (ROOT/("r30ca" if i>=131 else "r30c")/"fixtures"/(str(i)+".bin")).read_bytes()
def property_code():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);go=lambda l:j("e9",l)
    # ptr, length, scalar. Fixed-size trusted table with sorted range start keys.
    h("4885ff");z("bad");h("4881fe"+imm(SIZE));nz("bad");h("4889f8 4801f0");jb("bad")
    h("48b8"+b"PZGRP151".hex()+" 483907");nz("bad");h("817f08"+imm(COUNT));nz("bad");h("837f0c00");nz("bad");h("837f1000");nz("bad")
    h("81faffff1000");ja("bad");h("81fa00d80000");jb("valid");h("81faffdf0000");j("0f86","bad")
    L("valid");h("4531c0 41b9"+imm(COUNT))
    # upper_bound; unsigned keys
    L("loop");h("4539c8");j("0f83","finish");h("438d0408 d1e8 8b4cc710 39d1");ja("upper")
    h("448d4001");go("loop")
    L("upper");h("4189c1");go("loop")
    L("finish");h("4585c0");z("bad");h("418d40ff 8b44c714 83f87f");ja("bad");h("89c1 83e10f 83f90d");ja("bad");h("c3")
    L("bad");h("48c7c0eaffffff c3")
    return a.finish()
def boundaries():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);neg=lambda l:(h("4885c0"),j("0f88",l));go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    # input ptr,len, table ptr,len, out ptr, capacity (records of 8 bytes).
    h("4881fe00000100");ja("early");h("4885f6");z("input.ok");h("4885ff");z("early");h("4889f8 4801f0");jb("early")
    L("input.ok");h("4885d2");z("early");h("4881f9"+imm(SIZE));nz("early");h("4889d0 4801c8");jb("early")
    h("4981f901000100");ja("early");h("4d85c9");nz("out");h("4d85c0");nz("early");go("valid")
    L("out");h("4d85c0");z("early");h("4b8d04c8 4c39c0");jb("early")
    # out span vs input and table. Empty input doesn't overlap.
    h("4885f6");z("table.overlap");h("4839f8");j("0f86","table.overlap");h("4c8d1437 4d39d0");jb("early")
    L("table.overlap");h("4839d0");j("0f86","valid");h("4c8d140a 4d39d0");jb("early")
    L("valid");h("53 4154 4155 4156 4157 4883ec50 4989fc 4989f5 4989d6 4d89c7 4c89cb")
    # Validate trusted data header even for empty input via scalar 0.
    h("4c89f7 be"+imm(SIZE)+" 31d2");call("property");neg("done")
    h("c744243400000000")
    L("restart");h("31c0 48890424 4889442408 48c744241001000000 4889442418 4889442420")
    h("837c243400");z("loop");h("49c70700000000")
    L("loop");h("488b0424 4c39e8");z("finish")
    h("498d3c04 4c89ee 4829c6");call("decode");neg("done")
    h("89c2 48c1e820 89442430 4c89f7 be"+imm(SIZE));call("property");neg("done")
    h("89442428 83e00f 8944242c 48837c240800");z("update")
    h("8b4c2418")
    # GB3 CR x LF.
    h("83f901");nz("controls");h("83f802");z("update")
    L("controls");h("83f901");jb("control.current");h("83f903");j("0f86","boundary")
    L("control.current");h("83f801");jb("hangul");h("83f803");j("0f86","boundary")
    L("hangul");h("83f909");nz("hangul.v");h("83f809");z("update");h("83f80a");z("update");h("83f80c");z("update");h("83f80d");z("update")
    L("hangul.v");h("83f90a");z("hangul.vt");h("83f90c");nz("hangul.t")
    L("hangul.vt");h("83f80a");z("update");h("83f80b");z("update")
    L("hangul.t");h("83f90b");z("hangul.tt");h("83f90d");nz("extend")
    L("hangul.tt");h("83f80b");z("update")
    L("extend");h("83f804");z("update");h("83f805");z("update");h("83f808");z("update");h("83f907");z("update")
    # GB9c Indic conjunct state.
    h("8b542428 83e260 83fa20");nz("emoji");h("837c242402");z("update")
    L("emoji");h("f744242810000000");z("regional");h("837c242002");z("update")
    L("regional");h("83f806");nz("boundary");h("83f906");nz("boundary");h("837c241c01");z("update")
    L("boundary");call("append")
    L("update")
    # Update RI parity.
    h("8b44242c 83f806");nz("ri.reset");h("8374241c01");go("ep")
    L("ri.reset");h("c744241c00000000")
    L("ep");h("f744242810000000");z("ep.extend");h("c744242001000000");go("indic")
    L("ep.extend");h("837c242001");nz("ep.reset");h("83f804");z("indic");h("83f805");nz("ep.reset");h("c744242002000000");go("indic")
    L("ep.reset");h("c744242000000000")
    L("indic");h("8b542428 83e260 83fa20");nz("indic.link");h("c744242401000000");go("advance")
    L("indic.link");h("83fa40");z("advance");h("83fa60");nz("indic.reset");h("837c242400");z("advance");h("c744242402000000");go("advance")
    L("indic.reset");h("c744242400000000")
    L("advance");h("89442418 8b442430 48010424 48ff442408");go("loop")
    L("finish");h("4d85ed");z("pass.end");call("append")
    L("pass.end");h("488b442410 837c243400");nz("done");h("4885db");z("done");h("4839d8");ja("space");h("c744243401000000");go("restart")
    # append helper: record current byte + scalar indexes, advance count.
    L("append");h("488b442418 837c243c00");z("append.count")
    h("8b4c2408 41890cc7 8b4c2410 41894cc704")
    L("append.count");h("48ff442418 c3")
    L("space");h("48c7c0e4ffffff");go("done")
    L("done");h("4883c450 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("decode");a.b.extend(old(123))
    L("property");a.b.extend(property_code())
    return a.finish()
def action_code():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);neg=lambda l:(h("4885c0"),j("0f88",l));go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    # state,size, action,shift, desc,desc_size. Desc = table ptr,size, insert ptr,size.
    h("4885ff");z("early");h("4881fe20080000");nz("early");h("488d8720080000 4839f8");jb("early")
    h("83fa01");jb("early");h("83fa0b");ja("early");h("83f901");ja("early");h("85c9");z("flags.ok");h("83fa04");ja("early")
    L("flags.ok");h("4983f920");nz("early");h("4d85c0");z("early");h("498d4020 4c39c0");jb("early")
    h("53 4154 4155 4156 4157 4881ec20290000 4989fc 4189d5 4189ce 4d89c3")
    h("f3410f6f03 f30f7f0424 f3410f6f4310 f30f7f442410")
    # descriptors and disjoint source spans; no pointer safety beyond mapped-span contract.
    h("488b0424 4885c0");z("bad");h("48817c2408"+imm(SIZE));nz("bad");h("488d88"+imm(SIZE)+" 4839c1");jb("bad")
    h("4c39e1");j("0f86","insert.check");h("498d942420080000 4839d0");jb("bad")
    L("insert.check");h("4183fd06");z("insert.allowed");h("488b442410 480b442418");nz("bad");go("copy.state")
    L("insert.allowed");h("488b4c2418 4881f900040000");ja("bad");h("4885c9");z("copy.state");h("488b442410 4885c0");z("bad")
    h("4801c1");jb("bad");h("4c39e1");j("0f86","copy.state");h("498d942420080000 4839d0");jb("bad")
    L("copy.state");h("4c89e6 4c8dbc2480000000 4c89ff b904010000 fc f348a5")
    h("41813f00040000");ja("bad");h("41817f0c00040000");ja("bad");h("498b4710 490b4718");nz("bad")
    h("498dbf20040000 418b770c ba01000000");call("measure");neg("done")
    call("bound");neg("done");h("89442420 c7442424ffffffff c7442428ffffffff 31c0")
    # Find exact existing cursor and anchor boundaries; comparison indexes are scalar numbers.
    L("find");h("3b442420");j("0f83","found");h("8b94c404090000 413b5704");nz("find.anchor");h("89442424")
    L("find.anchor");h("413b5708");nz("find.next");h("89442428")
    L("find.next");h("ffc0");go("find")
    L("found");h("8b442424 8b4c2428 89c2 09ca");j("0f88","range")
    for i,n in ((1,"left"),(2,"right"),(3,"home"),(4,"end"),(5,"all"),(7,"backspace"),(8,"delete")):
        h("4183fd"+f"{i:02x}");z(n)
    go("invoke")
    L("left");h("4585f6");nz("left.step");h("39c8");z("left.step");h("0f47c1");go("move")
    L("left.step");h("85c0");z("move");h("ffc8");go("move")
    L("right");h("4585f6");nz("right.step");h("39c8");z("right.step");h("0f42c1");go("move")
    L("right.step");h("8b542420 ffca 39d0");j("0f83","move");h("ffc0");go("move")
    L("home");h("31c0");go("move")
    L("end");h("8b442420 ffc8")
    L("move");h("8b84c404090000 41894704 4585f6");nz("commit");h("41894708");go("commit")
    L("all");h("8b442420 ffc8 8b84c404090000 41894704 41c7470800000000");go("commit")
    L("backspace");h("39c8");nz("invoke");h("85c0");z("commit");h("ffc8");go("expand")
    L("delete");h("39c8");nz("invoke");h("8b542420 ffca 39d0");j("0f83","commit");h("ffc0")
    L("expand");h("8b84c404090000 41894708")
    L("invoke");h("4c89ff be20080000 4489ea 4489f1 4c8b442410 4c8b4c2418");call("scalar.action");neg("done")
    # Re-segment after edit. Snap each endpoint forward to next grapheme boundary.
    call("bound");neg("done");h("89442420 31c0 31d2")
    L("snap");h("3b442420");j("0f83","bad");h("8b8cc404090000")
    h("f7c201000000");nz("snap.anchor");h("413b4f04");jb("snap.anchor");h("41894f04 83ca01")
    L("snap.anchor");h("f7c202000000");nz("snap.next");h("413b4f08");jb("snap.next");h("41894f08 83ca02")
    L("snap.next");h("83fa03");z("commit");h("ffc0");go("snap")
    L("commit");h("4c89fe 4c89e7 b904010000 fc f348a5 31c0");go("done")
    L("bad");h("48c7c0eaffffff");go("done")
    L("range");h("48c7c0deffffff")
    L("done");h("4881c420290000 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("bound");h("4883ec08 498d7f20 418b37 488b542410 488b4c2418 4c8d842410090000 41b901040000");call("segment");h("4883c408 c3")
    L("measure");a.b.extend(old(129))
    L("segment");a.b.extend(boundaries())
    L("scalar.action");a.b.extend(old(131))
    return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((ROOT/"r30ca/fixtures/editable.pzc").read_bytes())
    data=asset();assert sha(data).hex()==DATA_PIN
    (out/"grapheme.pzg").write_bytes(data);tab.append((133,1,data,16,1))
    for i,b in ((134,property_code()),(135,boundaries()),(136,action_code())):
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0))
    raw=catalog(tab);(out/"grapheme.pzc").write_bytes(raw);print("catalog",sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
