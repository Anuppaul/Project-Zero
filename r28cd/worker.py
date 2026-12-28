"""External literal byte layout for fixed, lab-only failure stimuli."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
# Lab wire order chosen to exercise size-specific as well as general branches.
MODES=(("cpu-soft","cpu-soft",6000),("short-inspect","short-inspect",2000),("short","short",2000),("cpu-hard","cpu-hard",6000),("stderr","stderr",2000),("oversize","oversize",2000),("late-reap","late-reap",250),("success","success",2000),("wall","wall",250),("empty","empty",2000))
def layout():
    a=Image();h,L,j=a.h,a.label,a.rel
    def sc(n):h("b8"+imm(n)+" 0f05")
    def go(l):j("e9",l)
    def nz(l):j("0f85",l)
    def z(l):j("0f84",l)
    def jb(l):j("0f82",l)
    def neg(l):h("4885c0");j("0f88",l)
    def zero(l):h("4885c0");nz(l)
    h("4989e7 4881ec00010000 4989e4 fc 4c89e7 31c0 b920000000 f348ab")
    h("49833f02");nz("bad")
    for i,(name,_,_) in enumerate(MODES):
        h("498b7710");j("488d3d","arg."+str(i));h("b9"+imm(len(name)+1)+" f3a6");nz("next."+str(i))
        h("41bd"+imm(i));go("setup");L("next."+str(i))
    go("bad")
    L("setup")
    # CPU profiles are hardcoded: soft=1/hard=2 except hard-exhaustion 1/1.
    j("4c8d35","soft");h("4183fd03");nz("profile");j("4c8d35","hard");L("profile")
    for i,res in enumerate((0,1,4,7,9)):
        off=16*i
        h("31ff be"+imm(res)+" 31d2 4d89e2");sc(302);zero("bad")
        h("498b0424 493b86"+imm(off));jb("bad")
        h("498b442408 493b86"+imm(off+8));jb("bad")
        h("31ff be"+imm(res)+" 498d96"+imm(off)+" 4531d2");sc(302);zero("bad")
        h("31ff be"+imm(res)+" 31d2 4d89e2");sc(302);zero("bad")
        h("498b0424 493b86"+imm(off));nz("bad")
        h("498b442408 493b86"+imm(off+8));nz("bad")
    # Reset SIGXCPU disposition and unblock signals explicitly.
    h("bf18000000 498db42420000000 31d2 41ba08000000");sc(13);zero("bad")
    h("bf02000000 498db42420000000 31d2 41ba08000000");sc(14);zero("bad")
    h("bf26000000 be01000000 31d2 4531d2 4531c0");sc(157);zero("bad")
    h("bf03000000 beffffffff 31d2");sc(436);zero("bad")
    for i,(name,_,_) in enumerate(MODES):
        h("4183fd"+format(i,"02x"));z("run."+name)
    go("bad")
    L("run.cpu-soft");L("run.cpu-hard");h("ebfe")
    L("run.empty");go("ok")
    L("run.short-inspect");L("run.short");L("run.success");go("one")
    L("run.stderr");h("bf02000000");j("488d35","byte");h("ba01000000");sc(1);h("83f801");nz("bad");go("one")
    L("run.oversize")
    # Anonymous private zero pages, deliberately 1 byte over receipt payload cap.
    h("31ff be01001000 ba03000000 41ba22000000 41b8ffffffff 4531c9");sc(9);neg("bad")
    h("4889c6 bf01000000 ba01001000");sc(1);h("3d01001000");nz("bad");go("ok")
    L("run.late-reap");L("run.wall")
    h("31ff 498db42440000000 ba01000000");sc(0);h("83f801");nz("bad")
    L("one");h("bf01000000");j("488d35","byte");h("ba01000000");sc(1);h("83f801");nz("bad")
    L("ok");h("31ff");go("exit")
    L("bad");h("bf46000000")
    L("exit");sc(60);h("0f0b")
    L("byte");a.b.extend(b"x")
    for i,(name,_,_) in enumerate(MODES):L("arg."+str(i));a.b.extend(name.encode()+b"\0")
    for name,profile in (("soft",((1,2),(4194304,4194304),(0,0),(64,64),(67108864,67108864))),("hard",((1,1),(4194304,4194304),(0,0),(64,64),(67108864,67108864)))):
        L(name)
        for s,v in profile:a.b.extend(struct.pack("<QQ",s,v))
    return elf(a.finish())
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=out/"dbes-lab-worker";p.write_bytes(b);p.chmod(0o755);(out/"dbes-lab-worker.hex").write_text(b.hex(" ")+"\n")
    print(len(b),hashlib.sha256(b).hexdigest())
