"""External byte packing only: self-contained fixed native release bundle manager."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
PINS=(
 ("r28cj/dbes-marked-lifecycle-guardian",44506,"f49d9346130b8988ddf9b28e4a53e346088bc95cddbba31c33e14c1394b8be49"),
 ("r28cj/dbes-marked-receipt-quarantine",1849,"d887edcad45fcaeb231b85ff2412f852ace1f65a3d922c7af0e691d4f9b65e8c"),
 ("r28cj/dbes-marked-receipt-confirm",4317,"da64c2fd5e337d3cd0dcd3ff892dfacaf7de1def7fb1ceac6d4c297064f3a62d"),
 ("r28ck/dbes-recovery-state",6795,"ea21a2cc41b363e88ae53500daa36af09e202aa29ecb6414afad3e313b667832"),
)
STATES=(".pz-candidate.stage","candidate.disabled","candidate.active")
ACK="owner-verified-quiescent"
# src, dst, requires ack, sync files
OPS=(("install",0,1,False,True),("activate",1,2,True,True),("rollback",2,1,True,True),("verify-disabled",1,None,False,False),("verify-active",2,None,False,False),("resync-disabled",1,None,True,True),("resync-active",2,None,True,True))
def layout():
    blobs=[]
    for p,n,d in PINS:
        b=(ROOT/p).read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==d;blobs.append(b)
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);jb=lambda l:j("0f82",l);ja=lambda l:j("0f87",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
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
    def addr(reg,o):h({"rdi":"498dbc24","rsi":"498db424","rdx":"498d9424","r10":"4d8d9424"}[reg]+imm(o))
    def ptr(o,l):j("488d05",l);storeq(o)
    def stat(fd,o=0):edi(fd);addr("rsi",o);sc(5);zero("io")
    def same(o,p,offsets,target):
        for off in offsets:loadq(o+off);h("493b8424"+imm(p+off));nz(target)
    ST,PRE,ROOTST,DIRST,UID,LOCK,DIR,FD,OP,SYNC,COMMIT,SRC,DST,COUNT,SIZE,NAME,DATA,BUF,DENTS=0,144,288,432,576,580,584,588,592,596,600,608,616,624,628,632,640,1024,49152
    h("4989e7 4881ec00b00100 4989e4 fc");put(COMMIT,0)
    # FD7 is the release parent, FD0–6 retain selected tool's exact existing ABI.
    SEL,SLEN,SPIN,SBUF,EXE,MF,MD,MI,PARENT,ROOTPID,STATUS,ROOTSTATUS,ADOPTED,READBACK,ACT,TIME,MARK,RECHECK=648,652,656,57344,664,668,672,680,688,692,696,700,704,708,720,752,768,896
    # ACT occupies 32 bytes; TIME 16. Kernel signal mask size is 8.
    put(ADOPTED,0);put(READBACK,0);put(ROOTSTATUS,0xffffffff)
    h("49833f02");jb("usage")
    for i,(top,groups) in enumerate((
        ("guard",(("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout"),)),
        ("quarantine",None),
        ("confirm",(("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout"),("0","10","11","unknown-exit"),("owner-quiescent",))),
        ("state",None),
    )):
        h("498b7710");j("488d3d","top."+str(i));h("b9"+imm(len(top)+1)+" f3a6");nz("top.next."+str(i))
        put(SEL,i);ptr(SPIN,"pin."+str(i))
        if groups is not None:
            h("49833f"+f"{len(groups)+2:02x}");nz("usage")
            for k,g in enumerate(groups):
                for x,v in enumerate(g):
                    h("498bb7"+imm(24+8*k));j("488d3d",f"v.{i}.{k}.{x}");h("b9"+imm(len(v)+1)+" f3a6");z(f"v.ok.{i}.{k}")
                go("usage");L(f"v.ok.{i}.{k}")
            go("admit")
        elif i==1:
            h("49833f04");nz("usage")
            for k,(v,ack) in enumerate((("capture","owner-quiescent"),("stage","owner-quiescent"),("intent","owner-verified-quiescent"))):
                h("498b7718");j("488d3d","q."+str(k));h("b9"+imm(len(v)+1)+" f3a6");nz("q.next."+str(k))
                h("498b7720");j("488d3d","qack."+str(k));h("b9"+imm(len(ack)+1)+" f3a6");nz("usage");go("admit")
                L("q.next."+str(k))
            go("usage")
        else:
            h("49833f03");nz("state.reconcile")
            h("498b7718");j("488d3d","snapshot");h("b909000000 f3a6");nz("usage");go("admit")
            L("state.reconcile");h("49833f04");nz("usage")
            h("498b7718");j("488d3d","reconcile");h("b90a000000 f3a6");nz("usage")
            h("498b7720");j("488d3d","owner");h("b9"+imm(len(ACK)+1)+" f3a6");nz("usage");go("admit")
        L("top.next."+str(i))
    go("usage")
    L("admit");sc(107);store(UID)
    h("bf07000000");addr("rsi",ROOTST);sc(5);zero("usage")
    cmp(ROOTST+24,0o40700);nz("usage");load(UID);h("413b8424"+imm(ROOTST+28));nz("usage")
    h("bf07000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    h("bf08000000 beffffffff 31d2");sc(436);zero("io")
    h("bf07000000");j("488d35","dot");h("ba00000b00 4531d2");sc(257);h("4885c0");neg("lease.error");store(LOCK)
    edi(LOCK);addr("rsi",ST);sc(5);zero("lease.error");same(ROOTST,ST,(0,8,24),"lease.error")
    edi(LOCK);h("be06000000");sc(73);h("4883f8f5");z("busy");zero("lease.error")
    h("bf07000000");j("488d35","release.marker");addr("rdx",ST);h("41ba00010000");sc(262)
    h("4883f8fe");z("marker.absent");h("4885c0");z("marker.block");go("marker.uncertain")
    L("marker.absent")
    for i in (0,1):j("488d35","state."+str(i));call("absent")
    ptr(SRC,"state.2");h("bf07000000");loadq(SRC);h("4889c6 ba00000b00 4531d2");sc(257);h("4885c0");neg("tree");store(DIR)
    stat(DIR,DIRST);cmp(DIRST+24,0o40700);nz("tree");load(UID);h("413b8424"+imm(DIRST+28));nz("tree");call("source.identity")
    # Refuse release parent/active directory aliases for every tool directory FD.
    for fd in (3,4,5,6):
        if fd!=3:cmp(SEL,0);nz("fd.checked."+str(fd))
        h("bf"+imm(fd));addr("rsi",ST);sc(5);zero("usage")
        load(ST+24);h("2500f00000 3d00400000");nz("usage")
        for tag,o in (("parent",ROOTST),("active",DIRST)):
            loadq(o);h("493b8424"+imm(ST));nz(f"fd.{fd}.{tag}.ok")
            loadq(o+8);h("493b8424"+imm(ST+8));z("usage");L(f"fd.{fd}.{tag}.ok")
        L("fd.checked."+str(fd))
    put(SYNC,0);call("verify");call("source.identity")
    # Sealed selected installed readback, after exact entire-tree verification.
    j("488d3d","mem");h("be13000000");sc(319);h("4885c0");neg("io");store(EXE)
    edi(EXE);addr("rsi",SBUF);load(SLEN);h("89c2");call("write")
    edi(EXE);h("be40010000");sc(91);zero("io")
    edi(EXE);h("be09040000 ba3f000000");sc(72);zero("io")
    edi(EXE);h("be0a040000 31d2");sc(72);h("83f83f");nz("io")
    edi(EXE);addr("rsi",BUF);load(SLEN);h("89c2 4531d2");sc(17);h("413b8424"+imm(SLEN));nz("io")
    addr("rsi",BUF);addr("rdi",SBUF);load(SLEN);h("89c1 f3a6");nz("io")
    edi(EXE);addr("rsi",BUF);load(SLEN);h("4189c2 ba01000000");sc(17);zero("io")
    # Subreaper, verified kernel readback, SIGCHLD default, no_new_privs.
    h("bf24000000 be01000000 31d2 4531d2 4531c0");sc(157);zero("io")
    h("bf25000000");addr("rsi",READBACK);h("31d2 4531d2 4531c0");sc(157);zero("io");cmp(READBACK,1);nz("io")
    addr("rdi",ACT);h("31c0 b904000000 f348ab");h("bf11000000");addr("rsi",ACT);h("31d2 41ba08000000");sc(13);zero("io")
    h("bf26000000 be01000000 31d2 4531d2 4531c0");sc(157);zero("io");sc(39);store(PARENT)
    # Release-level intent is durable before child exists, in a different directory
    # and namespace from the data guardian's marker.
    addr("rdi",MARK);h("31c0 b910000000 f348ab")
    j("488d35","magic");addr("rdi",MARK);h("b908000000 f3a4")
    put(MARK+8,1);put(MARK+12,128)
    for src,dst in ((SEL,16),(PARENT,24),(UID,28)):
        load(src);store(MARK+dst)
    loadq(ROOTST);storeq(MARK+32);loadq(ROOTST+8);storeq(MARK+40)
    h("bf01000000");addr("rsi",TIME);sc(228);zero("io")
    loadq(TIME);h("4869c000ca9a3b 49038424"+imm(TIME+8));storeq(MARK+48)
    loadq(SPIN);h("4889c6");addr("rdi",MARK+56);h("b920000000 f3a4")
    addr("rdi",MARK+88);h("be10000000 31d2");sc(318);h("83f810");nz("io")
    h("bf3f000000");sc(95)
    h("bf07000000");j("488d35","release.marker");h("bac2000a00 41ba80010000");sc(257)
    h("4883f8ef");z("marker.block");h("4885c0");neg("marker.uncertain");store(MF)
    edi(MF);addr("rsi",ST);sc(5);zero("marker.uncertain")
    loadq(ST);storeq(MD);loadq(ST+8);storeq(MI)
    cmp(ST+24,0o100600);nz("marker.uncertain");cmpq(ST+16,1);nz("marker.uncertain");cmpq(ST+48,0);nz("marker.uncertain");load(UID);h("413b8424"+imm(ST+28));nz("marker.uncertain")
    edi(MF);addr("rsi",MARK);h("ba80000000");sc(1);h("3d80000000");nz("marker.uncertain")
    edi(MF);sc(74);zero("marker.uncertain");call("marker.identity");call("marker.reread");h("bf07000000");sc(74);zero("marker.uncertain")
    sc(57);h("4885c0");neg("marker.uncertain");z("child");store(ROOTPID)
    # Hold the release lease until ECHILD even if direct root already exited.
    L("drain");h("bfffffffff");addr("rsi",STATUS);h("31d2 4531d2");sc(61)
    h("4885c0");neg("drain.error");h("413b8424"+imm(ROOTPID));nz("adopted");load(STATUS);store(ROOTSTATUS);go("drain")
    L("adopted");put(ADOPTED,1);go("drain")
    L("drain.error");h("4883f8fc");z("drain");h("4883f8f6");nz("hold")
    call("marker.identity");call("marker.reread");h("bf07000000");j("488d35","release.marker");h("31d2");sc(263);zero("marker.uncertain")
    h("bf07000000");sc(74);zero("marker.removal.uncertain")
    cmp(ADOPTED,0);nz("child.bad");load(ROOTSTATUS);h("a8ff");nz("child.bad")
    for i,allowed in enumerate(((0,10,11,21,22,23,24,25,26,27,30,31,32,33,34,35,36,37,40,41,42,50,51,52,54,55,56),(0,1,2,3,4,5,40,41,54,55),(0,1,2,3,4,5,8,40,41,54,55),(0,1,40,41,42,43,44,45,46))):
        cmp(SEL,i);nz("exit.next."+str(i))
        for c in allowed:
            cmp(ROOTSTATUS,c<<8);nz(f"exit.no.{i}.{c}");h("bf"+imm(c));go("exit");L(f"exit.no.{i}.{c}")
        go("child.bad");L("exit.next."+str(i))
    go("child.bad")
    L("child");h("bf01000000 be09000000 31d2 4531d2 4531c0");sc(157);zero("child.setup")
    sc(110);h("413b8424"+imm(PARENT));nz("child.setup")
    # close_range CLOEXEC: sealed image FD may be used by execveat, but no release
    # authority or lease FD survives exec. FD0–6 passed unchanged.
    h("bf07000000 beffffffff ba04000000");sc(436);zero("child.setup")
    edi(EXE);j("488d35","empty");h("498d5710");addr("r10",ACT);h("41b800100000");sc(322)
    L("child.setup");h("bf46000000");go("exit")
    L("hold");sc(34);go("hold")
    L("marker.identity");h("bf07000000");j("488d35","release.marker");addr("rdx",ST);h("41ba00010000");sc(262);zero("marker.uncertain")
    loadq(MD);h("493b8424"+imm(ST));nz("marker.uncertain");loadq(MI);h("493b8424"+imm(ST+8));nz("marker.uncertain")
    cmp(ST+24,0o100600);nz("marker.uncertain");cmpq(ST+16,1);nz("marker.uncertain");cmpq(ST+48,128);nz("marker.uncertain");load(UID);h("413b8424"+imm(ST+28));nz("marker.uncertain");h("c3")
    L("marker.reread");edi(MF);addr("rsi",RECHECK);h("ba80000000 4531d2");sc(17);h("3d80000000");nz("marker.uncertain")
    addr("rsi",MARK);addr("rdi",RECHECK);h("b980000000 f3a6");nz("marker.uncertain")
    edi(MF);addr("rsi",RECHECK);h("ba01000000 41ba80000000");sc(17);zero("marker.uncertain");h("c3")
    L("absent");h("bf07000000");addr("rdx",ST);h("41ba00010000");sc(262);h("4883f8fe");z("absent.ok");h("4885c0");z("conflict");go("io");L("absent.ok");h("c3")
    L("source.identity");h("bf07000000");loadq(SRC);h("4889c6");addr("rdx",ST);h("41ba00010000");sc(262);zero("tree");same(DIRST,ST,(0,8,24),"tree");h("c3")
    L("verify")
    # Directory enumeration resets offset and counts exactly four non-dot names.
    edi(DIR);h("31f6 31d2");sc(8);zero("tree");put(COUNT,len(PINS));call("count")
    for i,(_,n,_) in enumerate(PINS):
        put(SIZE,n);ptr(NAME,"file."+str(i));ptr(DATA,"data."+str(i));call("file.verify")
        cmp(SEL,i);nz("not.selected."+str(i));put(SLEN,n);addr("rsi",BUF);addr("rdi",SBUF);h("b9"+imm(n)+" f3a4");L("not.selected."+str(i))
    h("c3")
    L("file.verify")
    edi(DIR);loadq(NAME);h("4889c6");addr("rdx",PRE);h("41ba00010000");sc(262);zero("tree")
    cmp(PRE+24,0o100500);nz("tree");cmpq(PRE+16,1);nz("tree");load(UID);h("413b8424"+imm(PRE+28));nz("tree");load(SIZE);h("493b8424"+imm(PRE+48));nz("tree")
    # O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC prevents FIFO following/blocking.
    edi(DIR);loadq(NAME);h("4889c6 ba00080a00 4531d2");sc(257);h("4885c0");neg("tree");store(FD)
    stat(FD);same(PRE,ST,(0,8,16,24,48,88,96,104,112),"tree")
    L("pread");edi(FD);addr("rsi",BUF);load(SIZE);h("89c2 4531d2");sc(17);h("4883f8fc");z("pread");h("413b8424"+imm(SIZE));nz("tree")
    addr("rsi",BUF);loadq(DATA);h("4889c7");load(SIZE);h("89c1 f3a6");nz("tree")
    edi(FD);addr("rsi",BUF);load(SIZE);h("4189c2 ba01000000");sc(17);zero("tree")
    cmp(SYNC,0);z("file.nosync");edi(FD);sc(74);zero("io")
    L("file.nosync");stat(FD);same(PRE,ST,(0,8,16,24,48,88,96,104,112),"tree")
    edi(DIR);loadq(NAME);h("4889c6");addr("rdx",ST);h("41ba00010000");sc(262);zero("tree");same(PRE,ST,(0,8,16,24,48,88,96,104,112),"tree")
    edi(FD);sc(3);zero("io");h("c3")
    L("count");edi(DIR);addr("rsi",DENTS);h("ba00200000");sc(217);h("4883f8fc");z("count");h("4885c0");neg("tree");z("count.end")
    h("4989c0");addr("rsi",DENTS);h("4989f1");L("count.record");h("4983f818");jb("tree");h("410fb74110 83f818");jb("tree");h("4c39c0");ja("tree")
    h("418079132e");nz("count.entry");h("4180791400");z("count.next");h("418079142e");nz("count.entry");h("4180791500");z("count.next")
    L("count.entry");cmp(COUNT,0);z("tree");h("41ff8c24"+imm(COUNT))
    L("count.next");h("4901c1 4929c0");nz("count.record");go("count")
    L("count.end");cmp(COUNT,0);nz("tree");h("c3")
    L("write");h("4189f8 4989f1 4189d5")
    L("write.loop");h("4585ed");z("write.done");h("4489c7 4c89ce 4489ea");sc(1);h("4883f8fc");z("write.loop");h("4885c0");j("0f8e","io");h("4901c1 4129c5");go("write.loop")
    L("write.done");h("c3")
    for n,c in (("usage",60),("conflict",61),("tree",62),("io",63),("busy",64),("lease.error",65),("marker.block",66),("marker.uncertain",67),("marker.removal.uncertain",68),("child.bad",69)):
        L(n);h("bf"+imm(c));go("exit")
    L("exit");sc(60);h("0f0b")
    for i,top in enumerate(("guard","quarantine","confirm","state")):L("top."+str(i));a.b.extend(top.encode()+b"\0")
    for i,groups in ((0,(("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout"),)),(2,(("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout"),("0","10","11","unknown-exit"),("owner-quiescent",)))):
        for k,g in enumerate(groups):
            for x,v in enumerate(g):L(f"v.{i}.{k}.{x}");a.b.extend(v.encode()+b"\0")
    for k,(v,ack) in enumerate((("capture","owner-quiescent"),("stage","owner-quiescent"),("intent","owner-verified-quiescent"))):
        L("q."+str(k));a.b.extend(v.encode()+b"\0");L("qack."+str(k));a.b.extend(ack.encode()+b"\0")
    for n,v in (("snapshot",b"snapshot\0"),("reconcile",b"reconcile\0"),("owner",ACK.encode()+b"\0"),("release.marker",b".pz-release.intent\0"),("magic",b"PZRELINT"),("mem",b"pz-active-release-tool\0"),("empty",b"\0"),("dot",b".\0")):L(n);a.b.extend(v)
    for i,n in enumerate(STATES):L("state."+str(i));a.b.extend(n.encode()+b"\0")
    for i,(p,_,d) in enumerate(PINS):
        L("file."+str(i));a.b.extend(Path(p).name.encode()+b"\0");L("pin."+str(i));a.b.extend(bytes.fromhex(d))
    for i,b in enumerate(blobs):L("data."+str(i));a.b.extend(b)
    return elf(a.finish())
if __name__=="__main__":
    d=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=d/"dbes-active-release-dispatch";p.write_bytes(b);p.chmod(0o755);p.with_suffix(".hex").write_text(b.hex(" ")+"\n");print(len(b),hashlib.sha256(b).hexdigest())
