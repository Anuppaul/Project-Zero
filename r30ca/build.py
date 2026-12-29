"""Literal x86-64 keyboard editor components and external catalog packing."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN="e4d02ac5ab95e5e7ea63e290428c42608519ded0670268c2cbc8af369c8f79cb"
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,36,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from("<6I",raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b"".join(b for _,_,b,_,_ in tab)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(tab),len(data),0)+b"".join(struct.pack("<6I",k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def old(i):return (ROOT/"r30c/fixtures"/(str(i)+".bin")).read_bytes()
def editor():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);neg=lambda l:(h("4885c0"),j("0f88",l));go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    # state: len,cursor,anchor,clipboard len (u32), 16 reserved bytes, text[1024], clip[1024].
    h("4885ff");z("early");h("4881fe20080000");nz("early");h("488d8720080000 4839f8");jb("early")
    h("83fa01");jb("early");h("83fa0b");ja("early");h("83f901");ja("early");h("85c9");z("flags.ok");h("83fa04");ja("early")
    L("flags.ok");h("83fa06");z("insert.args");h("4d85c0");nz("early");h("4d85c9");nz("early");go("args.ok")
    L("insert.args");h("4981f900040000");ja("early");h("4d85c9");z("args.ok");h("4d85c0");z("early");h("4b8d0408 4c39c0");jb("early");h("4839f8");j("0f86","args.ok");h("488d8720080000 4939c0");jb("early")
    L("args.ok");h("53 4154 4155 4156 4157 4881ec60040000 4989fc 4189d5 4189ce 4c89442420 4c894c2428")
    h("41813c2400040000");ja("bad");h("41817c240c00040000");ja("bad")
    h("498b442410 490b442418");nz("bad")
    # validate text and clip, obtaining scalar count.
    h("498d7c2420 418b3424 ba01000000");call("measure");neg("done");h("4189c7")
    h("498dbc2420040000 418b74240c ba01000000");call("measure");neg("done")
    h("418b442404 4439f8");ja("range");h("418b4c2408 4439f9");ja("range")
    # min/max endpoints, cursor retained in state. 
    h("89c2 39ca 0f47d1 89c3 39cb 0f42d9 89542408 895c240c")
    for k,name in ((1,"left"),(2,"right"),(3,"home"),(4,"end"),(5,"all"),(6,"insert"),(7,"backspace"),(8,"delete"),(9,"copy"),(10,"cut"),(11,"paste")):
        h("4183fd"+f"{k:02x}");z(name)
    go("bad")
    L("left");h("4585f6");nz("left.step");h("39da");nz("left.collapse")
    L("left.step");h("85c0");z("move");h("ffc8");go("move")
    L("left.collapse");h("89d0");go("move")
    L("right");h("4585f6");nz("right.step");h("39da");nz("right.collapse")
    L("right.step");h("4439f8");j("0f83","move");h("ffc0");go("move")
    L("right.collapse");h("89d8");go("move")
    L("home");h("31c0");go("move")
    L("end");h("4489f8")
    L("move");h("4189442404 4585f6");nz("ok");h("4189442408");go("ok")
    L("all");h("45897c2404 41c744240800000000");go("ok")
    L("insert");go("replace")
    L("backspace");h("39da");nz("delete.selection");h("85d2");z("ok");h("ff4c2408");go("delete.selection")
    L("delete");h("39da");nz("delete.selection");h("4439fa");j("0f83","ok");h("ff44240c")
    L("delete.selection");h("48c744242000000000 48c744242800000000");go("replace")
    L("copy");h("39da");z("ok");call("snapshot");neg("done");go("commit.clip")
    L("cut");h("39da");z("ok");call("snapshot");neg("done");h("48c744242000000000 48c744242800000000");go("replace")
    L("paste");h("41837c240c00");z("ok");h("498d842420040000 4889442420 418b44240c 4889442428")
    L("replace")
    # Insertion scalar count; check before mutation. Native replace disallows text overlap only; clip is distinct.
    h("488b7c2420 488b742428 ba01000000");call("measure");neg("done");h("03442408 89442410")
    h("498d7c2420 be00040000 418b1424 8b4c2408 448b44240c 4c8d4c2420");call("replace.native");neg("done")
    h("41890424 8b442410 4189442404 4189442408 4183fd0a");nz("ok")
    L("commit.clip");h("8b4c2418 41894c240c 488d742440 498dbc2420040000 fc f3a4");go("ok")
    L("snapshot");h("4883ec08 498d7c2420 418b3424 8b542418 8b4c241c 4c8d442450 41b900040000");call("copy.native");h("4883c408 89442420 c3")
    L("ok");h("31c0");go("done")
    L("bad");h("48c7c0eaffffff");go("done")
    L("range");h("48c7c0deffffff")
    L("done");h("4881c460040000 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    for name,i in (("measure",129),("replace.native",125),("copy.native",126)):
        L(name);a.b.extend(old(i))
    return a.finish()
def keysym():
    # keysym, X11 state -> packed action [low8], shift [bit8], UTF8 byte count [bits16..23], byte(s) high32.
    # printable ASCII with shift already resolved by caller; ctrl shortcuts only. No Alt/Super or non-ASCII mapping.
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);go=lambda l:j("e9",l)
    h("f7c6e8000000");nz("ignore");h("f7c604000000");nz("control")
    for k,n in ((0xff51,1),(0xff53,2),(0xff50,3),(0xff57,4)):
        h("81ff"+imm(k));z("move."+str(n))
    for k,n in ((0xff08,7),(0xffff,8)):
        h("81ff"+imm(k));z("action."+str(n))
    h("83ff20");jb("ignore");h("83ff7e");ja("ignore")
    h("89f8 48c1e020 480d06000100 c3")
    L("control");h("83cf20")
    for k,n in ((ord("a"),5),(ord("c"),9),(ord("x"),10),(ord("v"),11)):
        h("83ff"+f"{k:02x}");z("action."+str(n))
    go("ignore")
    for n in (1,2,3,4):
        L("move."+str(n));h("89f0 83e001 c1e008 83c8"+f"{n:02x}"+" c3")
    for n in (5,7,8,9,10,11):
        L("action."+str(n));h("b8"+imm(n)+" c3")
    L("ignore");h("31c0 c3")
    return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((ROOT/"r30c/fixtures/text.pzc").read_bytes())
    for i,b in ((131,editor()),(132,keysym())):
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0))
    raw=catalog(tab);(out/"editable.pzc").write_bytes(raw);print("catalog",sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
