"""Static trusted entry point for a sealed offline signature checker."""
import hashlib,sys
from pathlib import Path
from manifest import ROOT
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
HERE=Path(__file__).resolve().parent
CHECKER_SIZE=8368
CHECKER_PIN="387c466f0cf4d2620e1b20bfd6a0fb583de50903f912f87fd6aaacb6223d5093"
def layout(checker=None):
    b=(HERE/"dbes-auth-checker").read_bytes() if checker is None else checker
    assert len(b)==CHECKER_SIZE and hashlib.sha256(b).hexdigest()==CHECKER_PIN
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l)
    go=lambda l:j("e9",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l="io"):h("4885c0");nz(l)
    h("4989e7 4883ec20 4989e4 fc")
    h("49833f02");nz("usage");h("498b7710");j("488d3d","arg");h("b907000000 f3a6");nz("usage")
    for fd in range(5):
        h("bf"+imm(fd)+" be01000000 31d2");sc(72);h("4885c0");neg("usage")
    for fd in (3,4):
        h("bf"+imm(fd)+" be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    h("bf05000000 beffffffff 31d2");sc(436);zero()
    j("488d3d","name");h("be13000000");sc(319);h("4883f805");nz("io")
    j("4c8d0d","data");h("41bd"+imm(len(b)))
    L("write");h("4585ed");z("seal");h("bf05000000 4c89ce 4489ea");sc(1);h("4883f8fc");z("write")
    h("4885c0");j("0f8e","io");h("4901c1 4129c5");go("write")
    L("seal");h("bf05000000 be40010000");sc(91);zero()
    h("bf05000000 be09040000 ba3f000000");sc(72);zero()
    h("bf05000000 be0a040000 31d2");sc(72);h("83f83f");nz("io")
    # Original exact argv and empty environment; only sealed checker executes.
    h("49c7042400000000 bf05000000");j("488d35","null");h("498d5708 4d89e2 41b800100000");sc(322);go("io")
    L("usage");h("bf01000000");go("exit");L("io");h("bf04000000")
    L("exit");sc(60);h("0f0b")
    for n,v in (("arg","verify"),("name","pz-offline-release-auth"),("null","")):
        L(n);a.b.extend(v.encode()+b"\0")
    L("data");a.b.extend(b)
    return elf(a.finish())
if __name__=="__main__":
    p=Path(sys.argv[1]);b=layout();p.write_bytes(b);p.chmod(0o755)
    p.with_suffix(".hex").write_text(b.hex(" ")+"\n")
    print(len(b),hashlib.sha256(b).hexdigest())
