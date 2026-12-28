"""External literal layout: subreaper lease guardian and distinct lab variant."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
MODES=("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout")
PIN=("r28cf/dbes-supervised-publish",40070,"e8f28d2d8b42821aff29e90b1d29270e27a7697c3476d6f88f3164944c870ea6")
LAB=("r28ci/dbes-lab-orphan-worker",453,"4559c640a565373c6cc0ec10fdde76f7d331c957c94faa565664959e65596665")
def layout(lab=False):
    path,n,pin=LAB if lab else PIN
    image=(ROOT/path).read_bytes();assert len(image)==n and hashlib.sha256(image).hexdigest()==pin
    modes=("lab-hold","lab-root-exit") if lab else MODES
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);jae=lambda l:j("0f83",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l):h("4885c0");nz(l)
    def error(l):h("4885c0");neg(l)
    def put(o,v):h("41c78424"+imm(o)+imm(v))
    def load(o):h("418b8424"+imm(o))
    def loadq(o):h("498b8424"+imm(o))
    def store(o):h("41898424"+imm(o))
    def storeq(o):h("49898424"+imm(o))
    def cmp(o,v):h("4181bc24"+imm(o)+imm(v))
    def edi(o):h("418bbc24"+imm(o))
    def addr(reg,o):h({"rsi":"498db424","rdi":"498dbc24","rdx":"498d9424","r10":"4d8d9424"}[reg]+imm(o))
    LOCK,EXE,ROOTPID,PARENT,UID,STATUS,ROOTSTATUS,ADOPTED,TIMED,SELECT,DEV,INO,DEAD,TIME,SLEEP,ST,ACT,ARGV,ENV,READBACK,B=0,4,8,12,16,20,24,28,32,40,48,56,64,72,88,112,256,288,312,320,512
    h("4989e7 4881ec00b00000 4989e4 fc 4c89e7 31c0 b940000000 f348ab")
    h("49833f02");nz("admission")
    for i,name in enumerate(modes):
        h("498b7710");j("488d3d","arg."+str(i));h("b9"+imm(len(name)+1)+" f3a6");nz("next."+str(i))
        j("488d05","arg."+str(i));storeq(SELECT);put(324,i);go("admit");L("next."+str(i))
    go("admission");L("admit")
    for i in range(7):
        h("bf"+imm(i)+" be01000000 31d2");sc(72);error("admission")
    h("bf06000000");addr("rsi",ST);sc(5);zero("admission")
    cmp(ST+24,0o40700);nz("admission");sc(107);store(UID);h("413b8424"+imm(ST+28));nz("admission")
    loadq(ST);storeq(DEV);loadq(ST+8);storeq(INO)
    h("bf06000000 be03000000 31d2");sc(72);error("admission");h("a900002000");nz("admission")
    for i in (3,4,5):
        h("bf"+imm(i));addr("rsi",ST);sc(5);zero("admission")
        load(ST+24);h("2500f00000 3d00400000");nz("admission")
        loadq(DEV);h("493b8424"+imm(ST));nz("different."+str(i))
        loadq(INO);h("493b8424"+imm(ST+8));z("admission");L("different."+str(i))
    h("bf07000000 beffffffff 31d2");sc(436);zero("setup")
    # Independent OFD lock, same inode protocol as CH. Guardian keeps it.
    h("bf06000000");j("488d35","dot");h("ba00000b00 4531d2");sc(257);error("lease.error");store(LOCK)
    edi(LOCK);addr("rsi",ST);sc(5);zero("lease.error")
    loadq(DEV);h("493b8424"+imm(ST));nz("lease.error")
    loadq(INO);h("493b8424"+imm(ST+8));nz("lease.error")
    cmp(ST+24,0o40700);nz("lease.error");load(UID);h("413b8424"+imm(ST+28));nz("lease.error")
    edi(LOCK);h("be06000000");sc(73);h("4883f8f5");z("busy");zero("lease.error")
    h("bf"+imm(6));j("488d35","marker.name");addr("rdx",ST);h("41ba00010000");sc(262)
    h("4883f8fe");z("marker.absent");h("4885c0");z("marker.block");go("marker.uncertain")
    L("marker.absent")
    # Verify child subreaper in kernel, reset SIGCHLD so adopted exits are waitable.
    h("bf24000000 be01000000 31d2 4531d2 4531c0");sc(157);zero("setup")
    h("bf25000000");addr("rsi",READBACK);h("31d2 4531d2 4531c0");sc(157);zero("setup")
    cmp(READBACK,1);nz("setup")
    h("bf11000000");addr("rsi",ACT);h("31d2 41ba08000000");sc(13);zero("setup")
    h("bf26000000 be01000000 31d2 4531d2 4531c0");sc(157);zero("setup")
    sc(39);store(PARENT);put(SLEEP+8,5000000)
    j("488d3d","mem");h("be13000000");sc(319);error("setup");store(EXE)
    edi(EXE);j("488d35","image");h("ba"+imm(n));call("write")
    edi(EXE);h("be40010000");sc(91);zero("setup")
    edi(EXE);h("be09040000 ba3f000000");sc(72);zero("setup")
    edi(EXE);h("be0a040000 31d2");sc(72);h("83f83f");nz("setup")
    edi(EXE);addr("rsi",B);h("ba"+imm(n)+" 4531d2");sc(17);h("3d"+imm(n));nz("setup")
    j("488d35","image");addr("rdi",B);h("b9"+imm(n)+" f3a6");nz("setup")
    edi(EXE);addr("rsi",B);h("ba01000000 41ba"+imm(n));sc(17);zero("setup")
    # Persist an intent before any child exists. Presence, not marker contents,
    # is the admission authority after crash; malformed/partial names also block.
    MF,MD,MI,SELECT_ID,MARK,RECHECK=328,336,344,324,B,B+128
    addr("rdi",MARK);h("31c0 b910000000 f348ab")
    j("488d35","marker.magic");addr("rdi",MARK);h("b908000000 f3a4")
    put(MARK+8,1);put(MARK+12,128);put(MARK+16,1 if lab else 0)
    for src,dst in ((SELECT_ID,20),(PARENT,24),(UID,28)):
        load(src);store(MARK+dst)
    loadq(DEV);storeq(MARK+32);loadq(INO);storeq(MARK+40)
    call("now");error("setup");storeq(MARK+48)
    j("488d35","marker.pin");addr("rdi",MARK+56);h("b920000000 f3a4")
    addr("rdi",MARK+88);h("be10000000 31d2");sc(318);h("83f810");nz("setup")
    h("bf3f000000");sc(95)
    h("bf06000000");j("488d35","marker.name");h("bac2000a00 41ba80010000");sc(257)
    h("4883f8ef");z("marker.block");error("marker.uncertain");store(MF)
    edi(MF);addr("rsi",ST);sc(5);zero("marker.uncertain")
    loadq(ST);storeq(MD);loadq(ST+8);storeq(MI)
    cmp(ST+24,0o100600);nz("marker.uncertain");h("4983bc24"+imm(ST+16)+"01");nz("marker.uncertain")
    h("4983bc24"+imm(ST+48)+"00");nz("marker.uncertain");load(UID);h("413b8424"+imm(ST+28));nz("marker.uncertain")
    # Single small bounded write, short write fails closed and leaves marker.
    edi(MF);addr("rsi",MARK);h("ba80000000");sc(1);h("3d80000000");nz("marker.uncertain")
    edi(MF);sc(74);zero("marker.uncertain")
    call("marker.identity");call("marker.reread")
    h("bf06000000");sc(74);zero("marker.uncertain")
    call("now");error("marker.uncertain");h("48ba"+struct.pack("<Q",2000000000 if lab else 20000000000).hex()+" 4801d0");storeq(DEAD)
    sc(57);error("marker.uncertain");h("4885c0");z("child");store(ROOTPID)
    # While root lives, reap any adopted exits without losing its raw status.
    L("wait");h("ba01000000");call("reap");h("4885c0");neg("wait.error");nz("wait.got")
    call("now");error("timeout");h("493b8424"+imm(DEAD));jae("timeout");call("sleep");go("wait")
    L("wait.got");h("413b8424"+imm(ROOTPID));z("root.done");put(ADOPTED,1);go("wait")
    L("wait.error");h("4883f8fc");z("wait");go("hold")
    # Kill only owned unreaped root, never broad process groups or unknown PIDs.
    L("timeout");put(TIMED,1);edi(ROOTPID);h("be09000000");sc(62)
    L("timeout.wait");h("31d2");call("reap");h("4885c0");neg("timeout.error");h("413b8424"+imm(ROOTPID));z("root.done");put(ADOPTED,1);go("timeout.wait")
    L("timeout.error");h("4883f8fc");z("timeout.wait");go("hold")
    L("root.done");load(STATUS);store(ROOTSTATUS);cmp(TIMED,1);z("drain");call("now");error("late.root");h("493b8424"+imm(DEAD));jae("late.root");go("drain")
    L("late.root");put(TIMED,1)
    # Direct root is reaped; lock remains held until kernel reports ECHILD.
    # No arbitrary time limit for unkillable or deliberately live adoptees.
    L("drain");h("31d2");call("reap");h("4885c0");neg("drain.error");put(ADOPTED,1);go("drain")
    L("drain.error");h("4883f8fc");z("drain");h("4883f8f6");nz("hold") # -ECHILD = -10
    # ECHILD is the only clean-drain path that can retire this intent.
    call("marker.identity");call("marker.reread")
    h("bf06000000");j("488d35","marker.name");h("31d2");sc(263);zero("marker.uncertain")
    h("bf06000000");sc(74);zero("marker.removal.uncertain")
    cmp(TIMED,1);z("deadline.exit")
    load(ROOTSTATUS);h("a8ff");nz("root.bad")
    cmp(ADOPTED,1);z("adopted.exit")
    # Only contract exits from the exact frozen CF root are forwarded.
    for c in (0,10,11,21,22,23,24,25,26,27,30,31,32,33,34,35,36,37):
        cmp(ROOTSTATUS,c<<8);nz("next.exit."+str(c));h("bf"+imm(c));go("exit");L("next.exit."+str(c))
    go("root.bad")
    L("child");h("bf01000000 be09000000 31d2 4531d2 4531c0");sc(157);zero("child.bad")
    sc(110);h("413b8424"+imm(PARENT));nz("child.bad")
    j("488d05","argv0");storeq(ARGV);loadq(SELECT);storeq(ARGV+8)
    edi(EXE);j("488d35","empty");addr("rdx",ARGV);addr("r10",ENV);h("41b800100000");sc(322)
    L("child.bad");h("bf46000000");go("exit")
    # A wait API error other than EINTR/ECHILD must not implicitly release lease.
    L("hold");call("sleep");go("hold")
    L("now");h("bf01000000");addr("rsi",TIME);sc(228);h("4885c0");nz("now.bad")
    loadq(TIME);h("4869c000ca9a3b 49038424"+imm(TIME+8)+" c3")
    L("now.bad");h("48c7c0ffffffff c3")
    L("sleep");addr("rdi",SLEEP);h("31f6");sc(35);h("c3")
    L("reap");h("bfffffffff");addr("rsi",STATUS);h("4531d2");sc(61);h("c3")
    L("write");h("4189f8 4989f1 4189d5")
    L("write.loop");h("4585ed");z("write.ok");h("4489c7 4c89ce 4489ea");sc(1);h("4883f8fc");z("write.loop")
    h("4885c0");j("0f8e","setup");h("4901c1 4129c5");go("write.loop")
    L("write.ok");h("c3")
    for name,code in (("admission",30),("busy",40),("lease.error",41),("setup",42),("root.bad",50),("deadline.exit",51),("adopted.exit",52)):
        L(name);h("bf"+imm(code));go("exit")
    L("marker.identity")
    h("bf06000000");j("488d35","marker.name");addr("rdx",ST);h("41ba00010000");sc(262);zero("marker.uncertain")
    loadq(MD);h("493b8424"+imm(ST));nz("marker.uncertain")
    loadq(MI);h("493b8424"+imm(ST+8));nz("marker.uncertain")
    cmp(ST+24,0o100600);nz("marker.uncertain");h("4983bc24"+imm(ST+16)+"01");nz("marker.uncertain")
    h("4981bc24"+imm(ST+48)+imm(128));nz("marker.uncertain");load(UID);h("413b8424"+imm(ST+28));nz("marker.uncertain");h("c3")
    L("marker.reread");edi(MF);addr("rsi",RECHECK);h("ba80000000 4531d2");sc(17);h("3d80000000");nz("marker.uncertain")
    addr("rsi",MARK);addr("rdi",RECHECK);h("b980000000 f3a6");nz("marker.uncertain")
    edi(MF);addr("rsi",RECHECK);h("ba01000000 41ba80000000");sc(17);zero("marker.uncertain");h("c3")
    L("marker.block");h("bf36000000");go("exit")
    L("marker.uncertain");h("bf37000000");go("exit")
    L("marker.removal.uncertain");h("bf38000000");go("exit")
    L("exit");sc(60);h("0f0b")
    L("marker.name");a.b.extend(b".pz-guardian.intent\0")
    L("marker.magic");a.b.extend(b"PZINTN01")
    L("marker.pin");a.b.extend(bytes.fromhex(pin))
    for name,data in (("dot",b".\0"),("mem",b"pz-guardian-lab-orphan\0" if lab else b"pz-guardian-frozen-writer\0"),("argv0",b"dbes-lab-orphan-worker\0" if lab else b"dbes-supervised-publish\0"),("empty",b"\0")):
        L(name);a.b.extend(data)
    for i,name in enumerate(modes):L("arg."+str(i));a.b.extend(name.encode()+b"\0")
    L("image");a.b.extend(image)
    return elf(a.finish())
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    for name,lab in (("dbes-marked-lifecycle-guardian",False),("dbes-lab-marked-lifecycle-guardian",True)):
        b=layout(lab);p=out/name;p.write_bytes(b);p.chmod(0o755);(out/(name+".hex")).write_text(b.hex(" ")+"\n")
        print(name,len(b),hashlib.sha256(b).hexdigest())
