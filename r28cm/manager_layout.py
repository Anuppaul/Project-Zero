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
    def addr(reg,o):h({"rdi":"498dbc24","rsi":"498db424","rdx":"498d9424"}[reg]+imm(o))
    def ptr(o,l):j("488d05",l);storeq(o)
    def stat(fd,o=0):edi(fd);addr("rsi",o);sc(5);zero("io")
    def same(o,p,offsets,target):
        for off in offsets:loadq(o+off);h("493b8424"+imm(p+off));nz(target)
    ST,PRE,ROOTST,DIRST,UID,LOCK,DIR,FD,OP,SYNC,COMMIT,SRC,DST,COUNT,SIZE,NAME,DATA,BUF,DENTS=0,144,288,432,576,580,584,588,592,596,600,608,616,624,628,632,640,1024,49152
    h("4989e7 4881ec00e00000 4989e4 fc");put(COMMIT,0)
    for i,(name,src,dst,ack,sync) in enumerate(OPS):
        h("49833f"+("03" if ack else "02"));nz("next."+str(i))
        h("498b7710");j("488d3d","arg."+str(i));h("b9"+imm(len(name)+1)+" f3a6");nz("next."+str(i))
        if ack:h("498b7718");j("488d3d","ack");h("b9"+imm(len(ACK)+1)+" f3a6");nz("usage")
        put(OP,i);put(SYNC,int(sync));ptr(SRC,"state."+str(src))
        if dst is not None:ptr(DST,"state."+str(dst))
        else:h("31c0");storeq(DST)
        go("admit");L("next."+str(i))
    go("usage")
    L("admit");sc(107);store(UID)
    h("bf03000000");addr("rsi",ROOTST);sc(5);zero("usage")
    cmp(ROOTST+24,0o40700);nz("usage");load(UID);h("413b8424"+imm(ROOTST+28));nz("usage")
    h("bf03000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    h("bf04000000 beffffffff 31d2");sc(436);zero("io")
    h("bf03000000");j("488d35","dot");h("ba00000b00 4531d2");sc(257);h("4885c0");neg("lease.error");store(LOCK)
    edi(LOCK);addr("rsi",ST);sc(5);zero("lease.error");same(ROOTST,ST,(0,8,24),"lease.error")
    edi(LOCK);h("be06000000");sc(73);h("4883f8f5");z("busy");zero("lease.error")
    h("bf03000000");j("488d35","release.marker");addr("rdx",ST);h("41ba00010000");sc(262)
    h("4883f8fe");z("release.clear");h("4885c0");z("release.block");go("io")
    L("release.clear")
    # Check all alternate fixed states absent, and install requires source absent too.
    for i in range(3):
        j("488d05","state."+str(i));h("493b8424"+imm(SRC));nz("absent."+str(i));cmp(OP,0);nz("checked."+str(i))
        L("absent."+str(i));j("488d35","state."+str(i));call("absent");L("checked."+str(i))
    cmp(OP,0);nz("open.source")
    h("bf3f000000");sc(95)
    h("bf03000000");loadq(SRC);h("4889c6 ba c0010000");sc(258);zero("io")
    L("open.source");h("bf03000000");loadq(SRC);h("4889c6 ba00000b00 4531d2");sc(257);h("4885c0");neg("tree");store(DIR)
    stat(DIR,DIRST);cmp(DIRST+24,0o40700);nz("tree");load(UID);h("413b8424"+imm(DIRST+28));nz("tree")
    call("source.identity")
    cmp(OP,0);nz("preverify")
    for i,(_,n,_) in enumerate(PINS):
        edi(DIR);j("488d35","file."+str(i));h("bac1000a00 41ba40010000");sc(257);h("4885c0");neg("io");store(FD)
        # Newly created regular handle, exact owner mode and single link.
        stat(FD);cmp(ST+24,0o100500);nz("tree");cmpq(ST+16,1);nz("tree");cmpq(ST+48,0);nz("tree");load(UID);h("413b8424"+imm(ST+28));nz("tree")
        edi(FD);j("488d35","data."+str(i));h("ba"+imm(n));call("write")
        edi(FD);sc(74);zero("io");edi(FD);sc(3);zero("io")
    L("preverify");call("verify");call("source.identity")
    cmp(SYNC,0);z("done");edi(DIR);sc(74);zero("io")
    loadq(DST);h("4885c0");z("resync")
    loadq(DST);h("4889c6");call("absent")
    h("bf03000000");loadq(SRC);h("4889c6 ba03000000");loadq(DST);h("4989c2 41b801000000");sc(316)
    h("4883f8ef");z("conflict");zero("io");put(COMMIT,1)
    # Verify same directory identity under destination name and source absent.
    loadq(SRC);h("4889c6");call("absent");loadq(DST);storeq(SRC);call("source.identity");call("verify");call("source.identity")
    L("resync");h("bf03000000");sc(74);zero("io");call("source.identity")
    L("done");h("31ff");go("exit")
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
    for n,c in (("usage",1),("conflict",2),("tree",3),("io",4),("busy",40),("lease.error",41)):
        L(n);h("bf"+imm(c));go("fail")
    L("fail");cmp(COMMIT,0);z("exit");h("bf05000000")
    L("release.block");h("bf36000000");go("exit")
    L("exit");sc(60);h("0f0b")
    L("release.marker");a.b.extend(b".pz-release.intent\0")
    for i,(n,*_) in enumerate(OPS):L("arg."+str(i));a.b.extend(n.encode()+b"\0")
    for i,n in enumerate(STATES):L("state."+str(i));a.b.extend(n.encode()+b"\0")
    L("ack");a.b.extend(ACK.encode()+b"\0");L("dot");a.b.extend(b".\0")
    for i,(p,_,_) in enumerate(PINS):L("file."+str(i));a.b.extend(Path(p).name.encode()+b"\0")
    for i,b in enumerate(blobs):L("data."+str(i));a.b.extend(b)
    return elf(a.finish())
if __name__=="__main__":
    d=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=d/"dbes-lifetime-release-manager";p.write_bytes(b);p.chmod(0o755);p.with_suffix(".hex").write_text(b.hex(" ")+"\n");print(len(b),hashlib.sha256(b).hexdigest())
