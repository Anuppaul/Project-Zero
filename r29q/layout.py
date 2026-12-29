"""Static sealed entry for independently anchored distribution trust."""
import hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"r29m"))
from manifest import ROOT
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
from selector_layout import select,strings
HERE=Path(__file__).resolve().parent
CHECKER_SIZE=32944
CHECKER_PIN="ac19441c3d8e867d289e68fc23d62b4ff9f479efd701f771aa20d24d5c914521"
def layout(checker=None):
    b=(HERE/"dbes-rollover-checker").read_bytes() if checker is None else checker
    assert len(b)==CHECKER_SIZE and hashlib.sha256(b).hexdigest()==CHECKER_PIN
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l)
    go=lambda l:j("e9",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l="io"):h("4885c0");nz(l)
    FIRST,RUN=8,12
    def put(o,v):h("41c78424"+imm(o)+imm(v))
    def load(o):h("418b8424"+imm(o))
    def edi(o):h("418bbc24"+imm(o))
    h("4989e7 4883ec20 4989e4 fc")
    select(a,h,L,j,put,FIRST,RUN,"usage")
    h("4531ed")
    L("fd.loop");h("4489ef be01000000 31d2");sc(72);h("4885c0");neg("usage")
    h("41ffc5");load(FIRST);h("4139c5");nz("fd.loop")
    h("41bd03000000")
    L("auth.loop");h("4489ef be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    h("41ffc5");load(FIRST);h("4139c5");nz("auth.loop")
    edi(FIRST);h("beffffffff 31d2");sc(436);zero()
    j("488d3d","name");h("be13000000");sc(319);h("413b8424"+imm(FIRST));nz("io")
    j("4c8d0d","data");h("41bd"+imm(len(b)))
    L("write");h("4585ed");z("seal");edi(FIRST);h("4c89ce 4489ea");sc(1);h("4883f8fc");z("write")
    h("4885c0");j("0f8e","io");h("4901c1 4129c5");go("write")
    L("seal");edi(FIRST);h("be40010000");sc(91);zero()
    edi(FIRST);h("be09040000 ba3f000000");sc(72);zero()
    edi(FIRST);h("be0a040000 31d2");sc(72);h("83f83f");nz("io")
    h("49c7042400000000");edi(FIRST);j("488d35","null");h("498d5708 4d89e2 41b800100000");sc(322);go("io")
    L("usage");h("bf01000000");go("exit");L("io");h("bf04000000")
    L("exit");sc(60);h("0f0b")
    strings(a,L)
    for n,v in (("name","pz-anchored-trust-checker"),("null","")):
        L(n);a.b.extend(v.encode()+b"\0")
    L("data");a.b.extend(b)
    return elf(a.finish())
if __name__=="__main__":
    p=Path(sys.argv[1]);b=layout();p.write_bytes(b);p.chmod(0o755)
    p.with_suffix(".hex").write_text(b.hex(" ")+"\n")
    print(len(b),hashlib.sha256(b).hexdigest())
