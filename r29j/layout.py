"""External byte packing: single-image static native transition bootstrap.

Literal instructions reuse R28-CN's cooperative directory admission,
exact file verification, staging/rename and sync patterns.
"""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
PIN="ca4b0eb4476bf2e5c205921da27e993b2d0fbbb4158e344bbf05394229dcb7f9"
N=69808
STAGE=".pz-transition.stage"
READY="transition.ready"
QUARANTINE=".pz-transition.quarantine"
NAME="dbes-transition-safe"
ACK="owner-verified-quiescent"

def layout():
    blob=(ROOT/"r29h"/NAME).read_bytes()
    assert len(blob)==N and hashlib.sha256(blob).hexdigest()==PIN
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l)
    jb=lambda l:j("0f82",l);ja=lambda l:j("0f87",l)
    go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l):h("4885c0");nz(l)
    def put(o,v):h("41c78424"+imm(o)+imm(v))
    def load(o):h("418b8424"+imm(o))
    def loadq(o):h("498b8424"+imm(o))
    def store(o):h("41898424"+imm(o))
    def storeq(o):h("49898424"+imm(o))
    def edi(o):h("418bbc24"+imm(o))
    def cmp(o,v):h("4181bc24"+imm(o)+imm(v))
    def cmpq(o,v):h("4981bc24"+imm(o)+imm(v))
    def addr(reg,o):h({"rdi":"498dbc24","rsi":"498db424","rdx":"498d9424"}[reg]+imm(o))
    def ptr(o,l):j("488d05",l);storeq(o)
    def stat(fd,o=0):edi(fd);addr("rsi",o);sc(5);zero("io")
    def same(o,p,offsets,target):
        for off in offsets:loadq(o+off);h("493b8424"+imm(p+off));nz(target)
    ST,PRE,ROOTST,DIRST,UID,LOCK,DIR,FD,OP,SYNC,COMMIT,SRC,COUNT=0,144,288,432,576,580,584,588,592,596,600,608,624
    MANAGED,ANCHOR,ARGV,ENV,BUF,DENTS=672,816,960,984,1024,73728
    h("4989e7 4881ec00500100 4989e4 fc");put(COMMIT,0)
    # install/verify/resync FD3; launch FD3 control FD4 managed FD5 anchor.
    for i,(name,argc,sync) in enumerate((("install",2,1),("verify",2,0),("resync",3,1),("launch",3,0),("recover-stage",3,1),("quarantine-stage",3,0))):
        h("49833f"+f"{argc:02x}");nz("next."+str(i))
        h("498b7710");j("488d3d","arg."+str(i));h("b9"+imm(len(name)+1)+" f3a6");nz("next."+str(i))
        if i in (2,4,5):
            h("498b7718");j("488d3d","ack");h("b9"+imm(len(ACK)+1)+" f3a6");nz("usage")
        put(OP,i);put(SYNC,sync);ptr(SRC,"stage" if i in (0,4,5) else "ready");go("admit");L("next."+str(i))
    go("usage")
    L("admit");sc(107);store(UID)
    def admit(fd,off):
        h("bf"+imm(fd));addr("rsi",off);sc(5);zero("usage")
        cmp(off+24,0o40700);nz("usage");load(UID);h("413b8424"+imm(off+28));nz("usage")
        h("bf"+imm(fd)+" be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    def distinct(o,p,name):
        loadq(o);h("493b8424"+imm(p));nz(name)
        loadq(o+8);h("493b8424"+imm(p+8));z("usage");L(name)
    admit(3,ROOTST);cmp(OP,3);nz("single")
    admit(4,MANAGED);admit(5,ANCHOR)
    distinct(ROOTST,MANAGED,"control.managed");distinct(ROOTST,ANCHOR,"control.anchor")
    distinct(MANAGED,ANCHOR,"managed.anchor")
    h("bf06000000 beffffffff 31d2");sc(436);zero("io");go("lease")
    L("single");h("bf04000000 beffffffff 31d2");sc(436);zero("io")
    L("lease");h("bf03000000");j("488d35","dot");h("ba00000b00 4531d2");sc(257);h("4885c0");neg("lease.error");store(LOCK)
    edi(LOCK);addr("rsi",ST);sc(5);zero("lease.error");same(ROOTST,ST,(0,8,24),"lease.error")
    edi(LOCK);h("be06000000");sc(73);h("4883f8f5");z("busy");zero("lease.error")
    cmp(OP,4);z("staged");cmp(OP,5);z("staged")
    j("488d35","stage");call("absent")
    cmp(OP,0);nz("open.source")
    j("488d35","ready");call("absent");h("bf3f000000");sc(95)
    h("bf03000000");loadq(SRC);h("4889c6 bac0010000");sc(258);zero("io")
    go("open.source")
    L("staged");j("488d35","ready");call("absent")
    cmp(OP,5);nz("open.source");j("488d35","quarantine");call("absent")
    L("open.source");h("bf03000000");loadq(SRC);h("4889c6 ba00000b00 4531d2");sc(257);h("4885c0");neg("tree");store(DIR)
    stat(DIR,DIRST);cmp(DIRST+24,0o40700);nz("tree");load(UID);h("413b8424"+imm(DIRST+28));nz("tree");call("source.identity")
    cmp(OP,5);z("quarantine.stage");cmp(OP,0);nz("preverify")
    edi(DIR);j("488d35","file");h("bac1000a00 41ba40010000");sc(257);h("4885c0");neg("io");store(FD)
    stat(FD);cmp(ST+24,0o100500);nz("tree");cmpq(ST+16,1);nz("tree");cmpq(ST+48,0);nz("tree");load(UID);h("413b8424"+imm(ST+28));nz("tree")
    edi(FD);j("488d35","data");h("ba"+imm(N));call("write")
    edi(FD);sc(74);zero("io");edi(FD);sc(3);zero("io")
    L("preverify");call("verify");call("source.identity")
    cmp(OP,3);z("launch")
    cmp(SYNC,0);z("done");edi(DIR);sc(74);zero("io")
    cmp(OP,0);z("publish");cmp(OP,4);nz("resync");L("publish")
    j("488d35","ready");call("absent")
    h("bf03000000");j("488d35","stage");h("ba03000000");j("4c8d15","ready");h("41b801000000");sc(316)
    h("4883f8ef");z("conflict");zero("io");put(COMMIT,1)
    j("488d35","stage");call("absent");ptr(SRC,"ready");call("source.identity");call("verify");call("source.identity")
    L("resync");h("bf03000000");sc(74);zero("io");call("source.identity")
    L("done");h("31ff");go("exit")
    # Owner-authorized preservation, not validation of arbitrary stage contents.
    L("quarantine.stage");edi(DIR);sc(74);zero("io");call("source.identity")
    j("488d35","ready");call("absent")
    h("bf03000000");j("488d35","stage");h("ba03000000");j("4c8d15","quarantine");h("41b801000000");sc(316)
    h("4883f8ef");z("conflict");zero("io");put(COMMIT,1)
    j("488d35","stage");call("absent");ptr(SRC,"quarantine");call("source.identity")
    j("488d35","ready");call("absent")
    go("resync")
    # Exact file is already captured in BUF except the EOF probe; that probe
    # uses a separate byte at BUF+N. Seal the checked native image.
    L("launch")
    distinct(DIRST,MANAGED,"tree.managed");distinct(DIRST,ANCHOR,"tree.anchor")
    j("488d35","stage");call("absent")
    j("488d3d","memname");h("be13000000");sc(319);h("4885c0");neg("io");store(FD)
    edi(FD);addr("rsi",BUF);h("ba"+imm(N));call("write")
    edi(FD);h("be40010000");sc(91);zero("io")
    edi(FD);h("be09040000 ba3f000000");sc(72);zero("io")
    edi(FD);h("be0a040000 31d2");sc(72);h("83f83f");nz("io")
    # Launcher argv is [fixed name, exactly one manager selector, NULL].
    ptr(ARGV,"file");h("498b4718");storeq(ARGV+8);h("31c0");storeq(ARGV+16);storeq(ENV)
    # Move authorized managed and anchor descriptors into the manager's
    # FD3/4 ABI; sealed executable is CLOEXEC FD6, and no other FD survives.
    h("bf04000000 be03000000 31d2");sc(292);h("4883f803");nz("io")
    h("bf05000000 be04000000 31d2");sc(292);h("4883f804");nz("io")
    edi(FD);h("be06000000 ba00000800");sc(292);h("4883f806");nz("io")
    h("bf05000000");sc(3);zero("io")
    h("bf07000000 beffffffff 31d2");sc(436);zero("io")
    h("bf06000000");j("488d35","null");addr("rdx",ARGV)
    h("4d8d9424"+imm(ENV)+" 41b800100000");sc(322);go("io")
    L("absent");h("bf03000000");addr("rdx",ST);h("41ba00010000");sc(262);h("4883f8fe");z("absent.ok");h("4885c0");z("conflict");go("io");L("absent.ok");h("c3")
    L("source.identity");h("bf03000000");loadq(SRC);h("4889c6");addr("rdx",ST);h("41ba00010000");sc(262);zero("tree");same(DIRST,ST,(0,8,24),"tree");h("c3")
    L("verify")
    edi(DIR);h("31f6 31d2");sc(8);zero("tree");put(COUNT,1);call("count")
    edi(DIR);j("488d35","file");addr("rdx",PRE);h("41ba00010000");sc(262);zero("tree")
    cmp(PRE+24,0o100500);nz("tree");cmpq(PRE+16,1);nz("tree");load(UID);h("413b8424"+imm(PRE+28));nz("tree");cmpq(PRE+48,N);nz("tree")
    edi(DIR);j("488d35","file");h("ba00080a00 4531d2");sc(257);h("4885c0");neg("tree");store(FD)
    stat(FD);same(PRE,ST,(0,8,16,24,48,88,96,104,112),"tree")
    L("pread");edi(FD);addr("rsi",BUF);h("ba"+imm(N)+" 4531d2");sc(17);h("4883f8fc");z("pread");h("483d"+imm(N));nz("tree")
    addr("rsi",BUF);j("488d3d","data");h("b9"+imm(N)+" f3a6");nz("tree")
    edi(FD);addr("rsi",BUF+N);h("41ba"+imm(N)+" ba01000000");sc(17);zero("tree")
    cmp(SYNC,0);z("file.nosync");edi(FD);sc(74);zero("io")
    L("file.nosync");stat(FD);same(PRE,ST,(0,8,16,24,48,88,96,104,112),"tree")
    edi(DIR);j("488d35","file");addr("rdx",ST);h("41ba00010000");sc(262);zero("tree");same(PRE,ST,(0,8,16,24,48,88,96,104,112),"tree")
    edi(FD);sc(3);zero("io");h("c3")
    L("count");edi(DIR);addr("rsi",DENTS);h("ba00200000");sc(217);h("4883f8fc");z("count");h("4885c0");neg("tree");z("count.end")
    h("4989c0");addr("rsi",DENTS);h("4989f1");L("count.record");h("4983f818");jb("tree");h("410fb74110 83f818");jb("tree");h("4c39c0");ja("tree")
    h("418079132e");nz("count.entry");h("4180791400");z("count.next");h("418079142e");nz("count.entry");h("4180791500");z("count.next")
    L("count.entry");cmp(COUNT,0);z("tree");h("41ff8c24"+imm(COUNT));L("count.next");h("4901c1 4929c0");nz("count.record");go("count")
    L("count.end");cmp(COUNT,0);nz("tree");h("c3")
    L("write");h("4189f8 4989f1 4189d5")
    L("write.loop");h("4585ed");z("write.done");h("4489c7 4c89ce 4489ea");sc(1);h("4883f8fc");z("write.loop");h("4885c0");j("0f8e","io");h("4901c1 4129c5");go("write.loop")
    L("write.done");h("c3")
    for n,c in (("usage",1),("conflict",2),("tree",3),("io",4),("busy",40),("lease.error",41)):
        L(n);h("bf"+imm(c));go("fail")
    L("fail");cmp(COMMIT,0);z("exit");h("bf05000000")
    L("exit");sc(60);h("0f0b")
    for i,n in enumerate(("install","verify","resync","launch","recover-stage","quarantine-stage")):L("arg."+str(i));a.b.extend(n.encode()+b"\0")
    for n,v in (("stage",STAGE),("ready",READY),("quarantine",QUARANTINE),("ack",ACK),("dot","."),("file",NAME),("memname","pz-transition-manager"),("null","")):
        L(n);a.b.extend(v.encode()+b"\0")
    L("data");a.b.extend(blob)
    return elf(a.finish())

if __name__=="__main__":
    p=Path(sys.argv[1]);b=layout();p.write_bytes(b);p.chmod(0o755)
    p.with_suffix(".hex").write_text(b.hex(" ")+"\n")
    print(len(b),hashlib.sha256(b).hexdigest())
