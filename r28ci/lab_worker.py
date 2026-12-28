"""External literal layout: lab-only orphan stimulus, not production runtime."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
def layout():
    a=Image();h,L,j=a.h,a.label,a.rel
    h("48833c2402");j("0f85","bad")
    h("488b742410");j("488d3d","arg");h("b909000000 fc f3a6");j("0f85","other");h("4531ed");j("e9","admit")
    L("other");h("488b742410");j("488d3d","normal.arg");h("b90e000000 f3a6");j("0f85","bad");h("41bd01000000")
    L("admit")
    # Fixed two-process stimulus. Child deliberately does not set PDEATHSIG;
    # only a lab guardian may execute it, no arbitrary executable or network.
    h("bf01000000 beffffffff 31d2 b8b4010000 0f05 4885c0");j("0f85","bad")
    h("b839000000 0f05 4885c0");j("0f88","bad");j("0f84","child")
    h("4585ed");j("0f85","normal")
    L("parent");h("b822000000 0f05");j("e9","parent")
    L("normal");h("4883ec10 48c7042400000000 48c744240800e1f505 4889e7 31f6 b823000000 0f05 4885c0");j("0f85","bad");h("31ff");j("e9","exit")
    L("child");h("4883ec10")
    L("read");h("31ff 4889e6 ba01000000 31c0 0f05 4883f8fc");j("0f84","read")
    h("83f801");j("0f85","bad");h("31ff");j("e9","exit")
    L("bad");h("bf46000000")
    L("exit");h("b83c000000 0f05 0f0b")
    L("arg");a.b.extend(b"lab-hold\0");L("normal.arg");a.b.extend(b"lab-root-exit\0")
    return elf(a.finish())
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=out/"dbes-lab-orphan-worker";p.write_bytes(b);p.chmod(0o755);(out/"dbes-lab-orphan-worker.hex").write_text(b.hex(" ")+"\n")
    print(len(b),hashlib.sha256(b).hexdigest())
