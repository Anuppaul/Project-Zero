"""External literal layout of owner-bound, non-deleting recovery."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
def layout():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);ja=lambda l:j("0f87",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l):h("4885c0");nz(l)
    def load(o):h("418b8424"+imm(o))
    def loadq(o):h("498b8424"+imm(o))
    def store(o):h("41898424"+imm(o))
    def storeq(o):h("49898424"+imm(o))
    def cmp(o,v):h("4181bc24"+imm(o)+imm(v))
    def cmpq(o,v):h("4981bc24"+imm(o)+imm(v))
    def addr(reg,o):h({"rsi":"498db424","rdi":"498dbc24","rdx":"498d9424","r10":"4d8d9424"}[reg]+imm(o))
    ST,UID,DEV,INO,SIZE,SRC,DST=0,144,152,160,168,176,184
    h("4989e7 4881ec00010000 4989e4 fc")
    h("49833f03");nz("usage")
    for name in ("capture","stage","intent"):
        h("498b7710");j("488d3d","arg."+name);h("b9"+imm(len(name)+1)+" f3a6");nz("next."+name)
        h("498b7718");j("488d3d","intent.ack" if name=="intent" else "ack");h("b9"+imm(len("owner-verified-quiescent" if name=="intent" else "owner-quiescent")+1)+" f3a6");nz("usage")
        h("41c78424"+imm(216)+imm(1 if name=="intent" else 0))
        j("488d05","src."+name);storeq(SRC);j("488d05","dst."+name);storeq(DST);go("admit")
        L("next."+name)
    go("usage");L("admit")
    sc(107);store(UID)
    h("bf03000000");addr("rsi",ST);sc(5);zero("usage")
    cmp(ST+24,0o40700);nz("usage");load(UID);h("413b8424"+imm(ST+28));nz("usage")
    loadq(ST);storeq(200);loadq(ST+8);storeq(208)
    h("bf03000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    h("31ff be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a903002000");nz("usage")
    h("31ff");addr("rsi",ST);sc(5);zero("usage")
    cmp(ST+24,0o100600);nz("usage");cmpq(ST+16,1);nz("usage")
    load(UID);h("413b8424"+imm(ST+28));nz("usage")
    cmpq(ST+48,1048736);ja("usage")
    loadq(ST);storeq(DEV);loadq(ST+8);storeq(INO);loadq(ST+48);storeq(SIZE)
    h("bf04000000 beffffffff 31d2");sc(436);zero("io")
    # Independently OPEN "." through admitted directory FD: never flock the
    # caller-supplied open-file-description (could be shared across processes).
    h("bf"+imm(3));j("488d35","lease.dot");h("ba00000b00 4531d2");sc(257);h("4885c0");neg("lease.error");store(192)
    h("418bbc24"+imm(192));addr("rsi",ST);sc(5);h("4885c0");nz("lease.error")
    loadq(200);h("493b8424"+imm(ST));nz("lease.error")
    loadq(208);h("493b8424"+imm(ST+8));nz("lease.error")
    cmp(ST+24,0o40700);nz("lease.error");load(UID);h("413b8424"+imm(ST+28));nz("lease.error")
    h("418bbc24"+imm(192)+" be06000000");sc(73);h("4883f8f5");z("lease.busy");h("4885c0");nz("lease.error")
    cmp(216,1);z("marker.absent")
    h("bf"+imm(3));j("488d35","marker.name");addr("rdx",ST);h("41ba00010000");sc(262)
    h("4883f8fe");z("marker.absent");h("4885c0");z("marker.block");go("marker.uncertain")
    L("marker.absent")
    # Keep independently opened CLOEXEC fd in this process until terminal exit.

    # Before commit: no mutations until pinned source name and caller FD0 match.
    loadq(SRC);h("4889c6");call("identity");h("4885c0");nz("mismatch")
    h("31ff");sc(74);zero("io")
    loadq(SRC);h("4889c6");call("identity");h("4885c0");nz("mismatch")
    h("bf03000000");loadq(SRC);h("4889c6 ba03000000");loadq(DST);h("4989c2 41b801000000");sc(316)
    h("4883f8ef");z("collision");h("4885c0");nz("io")
    # Commit occurred: never claim rollback after this point.
    loadq(DST);h("4889c6");call("identity");h("4885c0");nz("uncertain")
    h("bf03000000");sc(74);zero("uncertain")
    loadq(DST);h("4889c6");call("identity");h("4885c0");nz("uncertain")
    h("31ff");go("exit")
    L("identity");h("bf03000000");addr("rdx",ST);h("41ba00010000");sc(262);h("4885c0");nz("identity.bad")
    loadq(DEV);h("493b8424"+imm(ST));nz("identity.bad")
    loadq(INO);h("493b8424"+imm(ST+8));nz("identity.bad")
    loadq(SIZE);h("493b8424"+imm(ST+48));nz("identity.bad")
    cmp(ST+24,0o100600);nz("identity.bad");cmpq(ST+16,1);nz("identity.bad")
    load(UID);h("413b8424"+imm(ST+28));nz("identity.bad");h("31c0 c3")
    L("identity.bad");h("b801000000 c3")
    for name,code in (("usage",1),("mismatch",2),("collision",3),("io",4),("uncertain",5)):
        L(name);h("bf"+imm(code));go("exit")
    L("lease.busy");h("bf28000000");go("exit")
    L("lease.error");h("bf29000000");go("exit")
    L("marker.block");h("bf36000000");go("exit")
    L("marker.uncertain");h("bf37000000");go("exit")
    L("exit");sc(60);h("0f0b")
    L("marker.name");a.b.extend(b".pz-guardian.intent\0")
    L("lease.dot");a.b.extend(b".\0")
    L("ack");a.b.extend(b"owner-quiescent\0")
    L("intent.ack");a.b.extend(b"owner-verified-quiescent\0")
    for name,src in (("capture",".pz-supervised.capture"),("stage",".pz-receipt.stage"),("intent",".pz-guardian.intent")):
        L("arg."+name);a.b.extend(name.encode()+b"\0")
        L("src."+name);a.b.extend(src.encode()+b"\0")
        L("dst."+name);a.b.extend((src+".quarantine").encode()+b"\0")
    return elf(a.finish())
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=out/"dbes-marked-receipt-quarantine";p.write_bytes(b);p.chmod(0o755);(out/"dbes-marked-receipt-quarantine.hex").write_text(b.hex(" ")+"\n")
    print(len(b),hashlib.sha256(b).hexdigest())
