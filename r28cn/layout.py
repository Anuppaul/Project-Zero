"""External byte packing only: self-contained fixed native release bundle manager."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
RUNTIME=(
 ("r28cj/dbes-marked-lifecycle-guardian",44506,"f49d9346130b8988ddf9b28e4a53e346088bc95cddbba31c33e14c1394b8be49"),
 ("r28cj/dbes-marked-receipt-quarantine",1849,"d887edcad45fcaeb231b85ff2412f852ace1f65a3d922c7af0e691d4f9b65e8c"),
 ("r28cj/dbes-marked-receipt-confirm",4317,"da64c2fd5e337d3cd0dcd3ff892dfacaf7de1def7fb1ceac6d4c297064f3a62d"),
 ("r28ck/dbes-recovery-state",6795,"ea21a2cc41b363e88ae53500daa36af09e202aa29ecb6414afad3e313b667832"),
)
PINS=(
 ("r28cm/dbes-lifetime-release-manager",62486,"e6fd0015cb0cddfbabcafcf949ddc54755077ea7f7b039838afae9ce9df89591"),
 ("r28cm/dbes-active-release-dispatch",66152,"2ecdb9e99e8d2d92a5fac5cfd539330def5e16971d1fcdf15cc8c88f35cfaac9"),
 ("r28cm/dbes-release-intent-quarantine",1656,"66b6150588ed71dae6334c5fa95c7c658654000ecb54583aa5d92cb98d1f0db5"),
)
STATES=(".pz-control.stage","control.ready")
ACK="owner-verified-quiescent"
# src, dst, requires ack, sync files
OPS=(("install",0,1,False,True),("activate",1,2,True,True),("rollback",2,1,True,True),("verify-disabled",1,None,False,False),("verify-active",2,None,False,False),("resync-disabled",1,None,True,True),("resync-active",2,None,True,True))
def layout():
    blobs=[]
    for p,n,d in PINS:
        b=(ROOT/p).read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==d;blobs.append(b)
    runtime=[]
    for p,n,d in RUNTIME:
        b=(ROOT/p).read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==d;runtime.append(b)
    assert blobs[0].endswith(b"".join(runtime)) and blobs[1].endswith(b"".join(runtime))
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);jb=lambda l:j("0f82",l);ja=lambda l:j("0f87",l);jae=lambda l:j("0f83",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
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
    ST,PRE,ROOTST,DIRST,UID,LOCK,DIR,FD,OP,SYNC,COMMIT,SRC,DST,COUNT,SIZE,NAME,DATA,BUF,DENTS=0,144,288,432,576,580,584,588,592,596,600,608,616,624,628,632,640,1024,73728
    h("4989e7 4881ec00500100 4989e4 fc");put(COMMIT,0)
    # control parent FD3, optional runtime parent FD4, report FD1 only.
    RROOT,RTREE,RLOCK,RSTATE,REPORT=68000,68144,648,652,81920
    for i,(name,ack,sync) in enumerate((("install",False,True),("verify",False,False),("resync",True,True),("handoff-disabled",False,False),("handoff-active",False,False))):
        h("49833f"+("03" if ack else "02"));nz("next."+str(i))
        h("498b7710");j("488d3d","arg."+str(i));h("b9"+imm(len(name)+1)+" f3a6");nz("next."+str(i))
        if ack:h("498b7718");j("488d3d","ack");h("b9"+imm(len(ACK)+1)+" f3a6");nz("usage")
        put(OP,i);put(SYNC,int(sync));ptr(SRC,"state.0" if i==0 else "state.1")
        go("admit");L("next."+str(i))
    go("usage")
    L("admit");sc(107);store(UID)
    h("bf03000000");addr("rsi",ROOTST);sc(5);zero("usage");cmp(ROOTST+24,0o40700);nz("usage");load(UID);h("413b8424"+imm(ROOTST+28));nz("usage")
    h("bf03000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    load(OP);h("83f803");jb("single")
    # Hand-off descriptor validation, output only pipe/FIFO.
    h("bf01000000");addr("rsi",ST);sc(5);zero("usage");load(ST+24);h("2500f00000 3d00100000");nz("usage")
    h("bf01000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("83e003 83f801");nz("usage")
    h("bf04000000");addr("rsi",RROOT);sc(5);zero("usage");cmp(RROOT+24,0o40700);nz("usage");load(UID);h("413b8424"+imm(RROOT+28));nz("usage")
    h("bf04000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    loadq(ROOTST);h("493b8424"+imm(RROOT));nz("distinct");loadq(ROOTST+8);h("493b8424"+imm(RROOT+8));z("usage")
    L("distinct");h("bf05000000 beffffffff 31d2");sc(436);zero("io");go("lease")
    L("single");h("bf04000000 beffffffff 31d2");sc(436);zero("io")
    L("lease");h("bf03000000");j("488d35","dot");h("ba00000b00 4531d2");sc(257);h("4885c0");neg("lease.error");store(LOCK)
    edi(LOCK);addr("rsi",ST);sc(5);zero("lease.error");same(ROOTST,ST,(0,8,24),"lease.error")
    edi(LOCK);h("be06000000");sc(73);h("4883f8f5");z("busy");zero("lease.error")
    # No stale stage, install must also require ready absent.
    j("488d35","state.0");call("absent")
    cmp(OP,0);nz("open.source")
    j("488d35","state.1");call("absent")
    h("bf3f000000");sc(95)
    h("bf03000000");loadq(SRC);h("4889c6 bac0010000");sc(258);zero("io")
    L("open.source");h("bf03000000");loadq(SRC);h("4889c6 ba00000b00 4531d2");sc(257);h("4885c0");neg("tree");store(DIR)
    stat(DIR,DIRST);cmp(DIRST+24,0o40700);nz("tree");load(UID);h("413b8424"+imm(DIRST+28));nz("tree");call("source.identity")
    cmp(OP,0);nz("preverify")
    for i,(_,n,_) in enumerate(PINS):
        edi(DIR);j("488d35","file."+str(i));h("bac1000a00 41ba40010000");sc(257);h("4885c0");neg("io");store(FD)
        stat(FD);cmp(ST+24,0o100500);nz("tree");cmpq(ST+16,1);nz("tree");cmpq(ST+48,0);nz("tree");load(UID);h("413b8424"+imm(ST+28));nz("tree")
        edi(FD);j("488d35","data."+str(i));h("ba"+imm(n));call("write")
        edi(FD);sc(74);zero("io");edi(FD);sc(3);zero("io")
    L("preverify");call("verify");call("source.identity")
    load(OP);h("83f803");jae("handoff")
    cmp(SYNC,0);z("done");edi(DIR);sc(74);zero("io")
    cmp(OP,0);nz("resync")
    j("488d35","state.1");call("absent")
    h("bf03000000");j("488d35","state.0");h("ba03000000");j("4c8d15","state.1");h("41b801000000");sc(316)
    h("4883f8ef");z("conflict");zero("io");put(COMMIT,1)
    j("488d35","state.0");call("absent");ptr(SRC,"state.1");call("source.identity");call("verify");call("source.identity")
    L("resync");h("bf03000000");sc(74);zero("io");call("source.identity")
    L("done");h("31ff");go("exit")
    # Pair verification: hold both locks, no mutation, exact pure handoff record.
    L("handoff")
    loadq(DIRST);h("493b8424"+imm(RROOT));nz("runtime.distinct");loadq(DIRST+8);h("493b8424"+imm(RROOT+8));z("usage")
    L("runtime.distinct")
    h("bf04000000");j("488d35","dot");h("ba00000b00 4531d2");sc(257);h("4885c0");neg("lease.error");store(RLOCK)
    edi(RLOCK);addr("rsi",ST);sc(5);zero("lease.error");same(RROOT,ST,(0,8,24),"lease.error")
    edi(RLOCK);h("be06000000");sc(73);h("4883f8f5");z("busy");zero("lease.error")
    call("release.clear")
    j("488d35","runtime.stage");call("runtime.absent")
    cmp(OP,3);nz("active")
    j("488d35","runtime.active");call("runtime.absent");ptr(RSTATE,"runtime.disabled");go("runtime.open")
    L("active");j("488d35","runtime.disabled");call("runtime.absent");ptr(RSTATE,"runtime.active")
    L("runtime.open");h("bf04000000");loadq(RSTATE);h("4889c6 ba00000b00 4531d2");sc(257);h("4885c0");neg("tree");store(DIR)
    stat(DIR,RTREE);cmp(RTREE+24,0o40700);nz("tree");load(UID);h("413b8424"+imm(RTREE+28));nz("tree");call("runtime.identity")
    edi(DIR);h("31f6 31d2");sc(8);zero("tree");put(COUNT,4);call("count")
    for i,(_,n,_) in enumerate(RUNTIME):
        put(SIZE,n);ptr(NAME,"runtime.file."+str(i));ptr(DATA,"runtime.data."+str(i));call("file.verify")
    call("runtime.identity");call("source.identity");call("release.clear")
    # Recheck stale and alternate name absence before issuing exact record.
    j("488d35","state.0");call("absent");j("488d35","runtime.stage");call("runtime.absent")
    cmp(OP,3);nz("active.check");j("488d35","runtime.active");call("runtime.absent");go("record")
    L("active.check");j("488d35","runtime.disabled");call("runtime.absent")
    L("record")
    addr("rdi",REPORT);h("31c0 b930000000 f348ab")
    j("488d35","magic");addr("rdi",REPORT);h("b908000000 f3a4")
    put(REPORT+8,1);put(REPORT+12,384)
    load(OP);h("83e802");store(REPORT+16);put(REPORT+20,3);put(REPORT+24,4)
    for o,k in ((ROOTST,32),(DIRST,48),(RROOT,64),(RTREE,80)):
        loadq(o);storeq(REPORT+k);loadq(o+8);storeq(REPORT+k+8)
    load(UID);store(REPORT+96)
    j("488d35","pins");addr("rdi",REPORT+104);h("b918010000 f3a4")
    h("bf01000000");addr("rsi",REPORT);h("ba80010000");sc(1);h("3d80010000");nz("io");go("done")
    L("release.clear");h("bf04000000");j("488d35","release.marker");addr("rdx",ST);h("41ba00010000");sc(262);h("4883f8fe");z("release.clear.ok");h("4885c0");z("release.block");go("io");L("release.clear.ok");h("c3")
    L("runtime.absent");h("bf04000000");addr("rdx",ST);h("41ba00010000");sc(262);h("4883f8fe");z("runtime.absent.ok");h("4885c0");z("conflict");go("io");L("runtime.absent.ok");h("c3")
    L("runtime.identity");h("bf04000000");loadq(RSTATE);h("4889c6");addr("rdx",ST);h("41ba00010000");sc(262);zero("tree");same(RTREE,ST,(0,8,24),"tree");h("c3")
    L("absent");h("bf03000000");addr("rdx",ST);h("41ba00010000");sc(262);h("4883f8fe");z("absent.ok");h("4885c0");z("conflict");go("io");L("absent.ok");h("c3")
    L("source.identity");h("bf03000000");loadq(SRC);h("4889c6");addr("rdx",ST);h("41ba00010000");sc(262);zero("tree");same(DIRST,ST,(0,8,24),"tree");h("c3")
    L("verify")
    # Directory enumeration resets offset and counts exactly four non-dot names.
    edi(DIR);h("31f6 31d2");sc(8);zero("tree");put(COUNT,len(PINS));call("count")
    for i,(_,n,_) in enumerate(PINS):
        put(SIZE,n);ptr(NAME,"file."+str(i));ptr(DATA,"data."+str(i));call("file.verify")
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
    for n,c in (("usage",1),("conflict",2),("tree",3),("io",4),("busy",40),("lease.error",41),("release.block",54)):
        L(n);h("bf"+imm(c));go("fail")
    L("fail");cmp(COMMIT,0);z("exit");h("bf05000000")
    L("exit");sc(60);h("0f0b")
    for i,n in enumerate(("install","verify","resync","handoff-disabled","handoff-active")):L("arg."+str(i));a.b.extend(n.encode()+b"\0")
    for i,n in enumerate(STATES):L("state."+str(i));a.b.extend(n.encode()+b"\0")
    for n,v in (("ack",ACK.encode()+b"\0"),("dot",b".\0"),("release.marker",b".pz-release.intent\0"),("runtime.stage",b".pz-candidate.stage\0"),("runtime.disabled",b"candidate.disabled\0"),("runtime.active",b"candidate.active\0"),("magic",b"PZCNHAND")):L(n);a.b.extend(v)
    for i,(p,_,_) in enumerate(PINS):L("file."+str(i));a.b.extend(Path(p).name.encode()+b"\0")
    for i,(p,_,_) in enumerate(RUNTIME):L("runtime.file."+str(i));a.b.extend(Path(p).name.encode()+b"\0")
    L("pins")
    for _,n,d in (*PINS,*RUNTIME):a.b.extend(n.to_bytes(8,"little")+bytes.fromhex(d))
    for i,b in enumerate(blobs):
        L("data."+str(i))
        if i==0:
            a.b.extend(b[:-sum(map(len,runtime))])
            for k,v in enumerate(runtime):L("runtime.data."+str(k));a.b.extend(v)
        else:a.b.extend(b)
    return elf(a.finish())
if __name__=="__main__":
    d=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=d/"dbes-compatible-release-bootstrap";p.write_bytes(b);p.chmod(0o755);p.with_suffix(".hex").write_text(b.hex(" ")+"\n");print(len(b),hashlib.sha256(b).hexdigest())
