"""External literal-byte layout of fixed supervisor/publication orchestration."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
MODES=("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout")
PINS=(("r28cb/dbes-resource-supervisor",32431,"381bb3e3b5629d63a5cd685b77029d13b9dcb3af651f8030b54bca25eca77809"),("r28ce/dbes-receipt-publish",3990,"e42a18e1ffa15c07674f9fe21c1b2b6384cc1d42e6c49ad6fbdcb94b6862e690"))
def layout():
    blobs=[]
    for p,n,d in PINS:
        b=(ROOT/p).read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==d;blobs.append(b)
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);jb=lambda l:j("0f82",l);ja=lambda l:j("0f87",l);jae=lambda l:j("0f83",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l):h("4885c0");nz(l)
    def error(l):h("4885c0");neg(l)
    def put(o,v):h("41c78424"+imm(o)+imm(v))
    def load(o):h("418b8424"+imm(o))
    def loadq(o):h("498b8424"+imm(o))
    def store(o):h("41898424"+imm(o))
    def storeq(o):h("49898424"+imm(o))
    def cmp(o,v):h("4181bc24"+imm(o)+imm(v))
    def cmpq(o,v):h("4981bc24"+imm(o)+imm(v))
    def edi(o):h("418bbc24"+imm(o))
    def addr(reg,o):h({"rsi":"498db424","rdi":"498dbc24","rdx":"498d9424","rax":"498d8424","r10":"4d8d9424"}[reg]+imm(o))
    SUP,PUB,CAP,PID,PARENT,SELECT,EXITSTR,PHASE,STATUS,RETURN,COUNT,UID,DEV,INO,DEAD,TIME,SLEEP,ST,ACT,ARGV,ENV,DDEV,DINO,B=0,4,8,12,16,24,32,40,44,48,52,56,64,72,80,88,104,128,272,304,336,344,352,512
    h("4989e7 4881ec00900000 4989e4 fc 4c89e7 31c0 b940000000 f348ab")
    h("49833f02");nz("admission")
    for i,name in enumerate(MODES):
        h("498b7710");j("488d3d","arg."+str(i));h("b9"+imm(len(name)+1)+" f3a6");nz("next."+str(i))
        j("488d05","arg."+str(i));storeq(SELECT);go("admit");L("next."+str(i))
    go("admission");L("admit")
    for i in range(7):
        h("bf"+imm(i)+" be01000000 31d2");sc(72);error("admission")
    h("bf06000000");addr("rsi",ST);sc(5);zero("admission")
    cmp(ST+24,0o40700);nz("admission");sc(107);store(UID);h("413b8424"+imm(ST+28));nz("admission")
    loadq(ST);storeq(DDEV);loadq(ST+8);storeq(DINO)
    h("bf06000000 be03000000 31d2");sc(72);error("admission");h("a900002000");nz("admission")
    # Refuse destination identity equal to any of the three authority roots.
    for i in (3,4,5):
        h("bf"+imm(i));addr("rsi",ST);sc(5);zero("admission")
        load(ST+24);h("2500f00000 3d00400000");nz("admission")
        loadq(DDEV);h("493b8424"+imm(ST));nz("different."+str(i))
        loadq(DINO);h("493b8424"+imm(ST+8));z("admission");L("different."+str(i))
    h("bf07000000 beffffffff 31d2");sc(436);zero("setup")
    # Independently OPEN "." through admitted directory FD: never flock the
    # caller-supplied open-file-description (could be shared across processes).
    h("bf"+imm(6));j("488d35","lease.dot");h("ba00000b00 4531d2");sc(257);h("4885c0");neg("lease.error");store(360)
    h("418bbc24"+imm(360));addr("rsi",ST);sc(5);h("4885c0");nz("lease.error")
    loadq(344);h("493b8424"+imm(ST));nz("lease.error")
    loadq(352);h("493b8424"+imm(ST+8));nz("lease.error")
    cmp(ST+24,0o40700);nz("lease.error");load(UID);h("413b8424"+imm(ST+28));nz("lease.error")
    h("418bbc24"+imm(360)+" be06000000");sc(73);h("4883f8f5");z("lease.busy");h("4885c0");nz("lease.error")
    # Keep independently opened CLOEXEC fd in this process until terminal exit.

    h("bf11000000");addr("rsi",ACT);h("31d2 41ba08000000");sc(13);zero("setup")
    h("bf26000000 be01000000 31d2 4531d2 4531c0");sc(157);zero("setup")
    sc(39);store(PARENT);put(SLEEP+8,5000000)
    # Two exact sealed executable images. No path lookup or caller code.
    for i,off in enumerate((SUP,PUB)):
        name="image."+str(i);b=blobs[i]
        j("488d3d","mem."+str(i));h("be13000000");sc(319);error("setup");store(off)
        edi(off);j("488d35",name);h("ba"+imm(len(b)));call("write")
        edi(off);h("be40010000");sc(91);zero("setup")
        edi(off);h("be09040000 ba3f000000");sc(72);zero("setup")
        edi(off);h("be0a040000 31d2");sc(72);h("83f83f");nz("setup")
        edi(off);addr("rsi",B);h("ba"+imm(len(b))+" 4531d2");sc(17);h("3d"+imm(len(b)));nz("setup")
        j("488d35",name);addr("rdi",B);h("b9"+imm(len(b))+" f3a6");nz("setup")
        edi(off);addr("rsi",B);h("ba01000000 41ba"+imm(len(b)));sc(17);zero("setup")
    # CB requires named regular, single-link output. Private capture only.
    h("bf3f000000");sc(95)
    h("bf06000000");j("488d35","capture.name");h("bac2000a00 41ba80010000");sc(257)
    h("4883f8ef");z("collision");error("setup");store(CAP)
    edi(CAP);addr("rsi",ST);sc(5);zero("uncertain")
    loadq(ST);storeq(DEV);loadq(ST+8);storeq(INO)
    cmp(ST+24,0o100600);nz("uncertain");cmpq(ST+16,1);nz("uncertain");cmpq(ST+48,0);nz("uncertain")
    load(UID);h("413b8424"+imm(ST+28));nz("uncertain")
    put(PHASE,0);call("run");h("83f802");z("wait.uncertain");h("83f801");z("supervisor.timeout")
    # The outer supervisor exit is selected exclusively from actual wait4.
    for c in (0,10,11):
        cmp(STATUS,c<<8);nz("next.exit."+str(c));put(RETURN,c);j("488d05","exitstr."+str(c));storeq(EXITSTR);go("publish")
        L("next.exit."+str(c))
    call("cleanup");go("supervisor.bad")
    L("supervisor.timeout");call("cleanup");h("bf23000000");go("exit")
    L("publish")
    # Unlink the exact captured inode before publisher exec. Retain only FD.
    call("cleanup")
    put(PHASE,1);call("run");h("4885c0");nz("publisher.uncertain")
    cmp(STATUS,0);z("published")
    load(STATUS);h("a8ff");nz("publisher.uncertain");h("c1e808 83f801");jb("publisher.uncertain");h("83f807");ja("publisher.uncertain")
    h("8d7814");go("exit") # 21..27 map CE's exit 1..7
    L("published");edi(RETURN);go("exit")
    # Shared bounded wait for a single direct child, 8 s per phase.
    L("run");call("now");error("run.fail");h("48ba"+struct.pack("<Q",8000000000).hex()+" 4801d0");storeq(DEAD)
    sc(57);error("run.fail");h("4885c0");z("child");store(PID)
    L("wait");call("reap");h("4885c0");neg("wait.error");nz("run.done")
    call("now");error("run.kill");h("493b8424"+imm(DEAD));jae("run.kill")
    call("sleep");go("wait")
    L("wait.error");h("4883f8fc");z("wait");go("run.fail")
    L("run.done");put(PID,0);call("now");error("run.fail");h("493b8424"+imm(DEAD));jae("kill.done");h("31c0 c3")
    L("run.kill");edi(PID);h("be09000000");sc(62)
    put(COUNT,400)
    L("kill.wait");call("reap");h("4885c0");neg("kill.error");nz("kill.done")
    L("kill.sleep");call("sleep");h("41ff8c24"+imm(COUNT));nz("kill.wait");go("run.fail")
    L("kill.error");h("4883f8fc");z("kill.sleep");go("run.fail")
    L("kill.done");put(PID,0);h("b801000000 c3")
    L("run.fail");h("b802000000 c3")
    # Child receives no arbitrary arguments/environment. Bind own parent death.
    L("child");h("bf01000000 be09000000 31d2 4531d2 4531c0");sc(157);zero("child.bad")
    sc(110);h("413b8424"+imm(PARENT));nz("child.bad")
    loadq(SELECT);storeq(ARGV+8);cmp(PHASE,0);nz("child.publisher")
    edi(CAP);h("be01000000 31d2");sc(292);h("83f801");nz("child.bad")
    j("488d05","argv.sup");storeq(ARGV);edi(SUP);go("child.exec")
    L("child.publisher");edi(CAP);h("31f6 31d2");sc(292);zero("child.bad")
    h("bf06000000 be03000000 31d2");sc(292);h("83f803");nz("child.bad")
    j("488d05","argv.pub");storeq(ARGV);loadq(EXITSTR);storeq(ARGV+16);edi(PUB)
    L("child.exec");j("488d35","empty");addr("rdx",ARGV);addr("r10",ENV);h("41b800100000");sc(322)
    L("child.bad");h("bf46000000");go("exit")
    # Cleanup only that inode which the runner created, never stale path.
    L("cleanup");h("bf06000000");j("488d35","capture.name");addr("rdx",ST);h("41ba00010000");sc(262);zero("uncertain")
    loadq(DEV);h("493b8424"+imm(ST));nz("uncertain")
    loadq(INO);h("493b8424"+imm(ST+8));nz("uncertain")
    cmp(ST+24,0o100600);nz("uncertain");cmpq(ST+16,1);nz("uncertain")
    load(UID);h("413b8424"+imm(ST+28));nz("uncertain")
    h("bf06000000");j("488d35","capture.name");h("31d2");sc(263);zero("uncertain")
    h("bf06000000");sc(74);zero("uncertain")
    edi(CAP);addr("rsi",ST);sc(5);zero("uncertain");cmpq(ST+16,0);nz("uncertain");h("c3")
    L("now");h("bf01000000");addr("rsi",TIME);sc(228);h("4885c0");nz("now.bad")
    loadq(TIME);h("4869c000ca9a3b 49038424"+imm(TIME+8)+" c3")
    L("now.bad");h("48c7c0ffffffff c3")
    L("sleep");addr("rdi",SLEEP);h("31f6");sc(35);h("c3")
    L("reap");edi(PID);addr("rsi",STATUS);h("ba01000000 4531d2");sc(61);h("c3")
    L("write");h("4189f8 4989f1 4189d5")
    L("write.loop");h("4585ed");z("write.ok");h("4489c7 4c89ce 4489ea");sc(1);h("4883f8fc");z("write.loop")
    h("4885c0");j("0f8e","setup");h("4901c1 4129c5");go("write.loop")
    L("write.ok");h("c3")
    for label,code in (("admission",30),("setup",31),("collision",32),("supervisor.bad",33),("uncertain",34),("publisher.uncertain",36),("wait.uncertain",37)):
        L(label);h("bf"+imm(code));go("exit")
    L("lease.busy");h("bf28000000");go("exit")
    L("lease.error");h("bf29000000");go("exit")
    L("exit");sc(60);h("0f0b")
    L("lease.dot");a.b.extend(b".\0")
    for n,b in (("mem.0",b"pz-integrated-supervisor\0"),("mem.1",b"pz-integrated-publisher\0"),("argv.sup",b"dbes-resource-supervisor\0"),("argv.pub",b"dbes-receipt-publish\0"),("capture.name",b".pz-supervised.capture\0"),("empty",b"\0")):
        L(n);a.b.extend(b)
    for i,n in enumerate(MODES):L("arg."+str(i));a.b.extend(n.encode()+b"\0")
    for c in (0,10,11):L("exitstr."+str(c));a.b.extend(str(c).encode()+b"\0")
    for i,b in enumerate(blobs):L("image."+str(i));a.b.extend(b)
    return elf(a.finish())
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=out/"dbes-leased-supervised-publish";p.write_bytes(b);p.chmod(0o755);(out/"dbes-leased-supervised-publish.hex").write_text(b.hex(" ")+"\n")
    print(len(b),hashlib.sha256(b).hexdigest())
