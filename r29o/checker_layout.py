"""Native distribution trust journal and authenticated execution."""
import hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"r29m"))
from manifest import ROOT,N,PUB,BODY,MANIFEST,profile,sha_native
from dynamic_elf import dynamic_elf
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
from selector_layout import select,strings
from policy import ROOT_PUB,P_BODY,P_N,EPOCHS,P_HEAD,P_SLOT,SLOTS
def layout():
    body,records=profile()
    a=Image();h,L,j=a.h,a.label,a.rel;ext=[]
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l)
    go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l="bad"):h("4885c0");nz(l)
    def extcall(slot):h("ff15");ext.append((len(a.b),slot));h("00000000")
    def put(o,v):h("41c78424"+imm(o)+imm(v))
    def load(o):h("418b8424"+imm(o))
    def loadq(o):h("498b8424"+imm(o))
    def store(o):h("41898424"+imm(o))
    def storeq(o):h("49898424"+imm(o))
    def edi(o):h("418bbc24"+imm(o))
    def addr(reg,o):h({"rdi":"498dbc24","rsi":"498db424","rdx":"498d9424","rcx":"498d8c24"}[reg]+imm(o))
    def cmp(o,v):h("4181bc24"+imm(o)+imm(v))
    FD,LEN,POS,PTR,FIRST,RUN=0,4,8,16,24,28
    EXECFD,ENV=992,1000
    TRUST,LOCK,UID,COUNT,GAP,ACTIVE,SYNC=550000,550004,550008,550012,550016,550020,550024
    PATHST,ROOTST,OLD,NEW,NAMEPTR=550032,550176,550320,550640,550960
    ST,POST,DIG,MAN,BUF=32,176,320,384,1024
    assert ST+144<=POST and POST+144<=DIG and DIG+32<=MAN and MAN+MANIFEST<=EXECFD and EXECFD+4<=ENV and ENV+8<=BUF and BUF+N<=TRUST and NAMEPTR+8<=0x95000
    # Stack is 16-byte aligned at the process entry; private bounded buffers.
    h("4989e7 4881ec00500900 4989e4 fc")
    select(a,h,L,j,put,FIRST,RUN,"bad")
    h("4531ed")
    L("fd.loop");h("4489ef be01000000 31d2");sc(72);h("4885c0");neg("bad")
    h("41ffc5");load(FIRST);h("4139c5");nz("fd.loop")
    h("41bd03000000")
    L("auth.loop");h("4489ef be03000000 31d2");sc(72);h("4885c0");neg("bad");h("a900002000");nz("bad")
    h("41ffc5");load(FIRST);h("4139c5");nz("auth.loop")
    edi(FIRST);h("beffffffff 31d2");sc(436);zero()
    extcall(0);h("85c0");neg("bad")
    # Trust directory is FD5 for verify/run, FD3 for trust administration.
    put(TRUST,5);load(RUN);h("83f802");j("0f82","trust.open");put(TRUST,3)
    L("trust.open");sc(107);store(UID);edi(TRUST);addr("rsi",ROOTST);sc(5);zero()
    cmp(ROOTST+24,0o40700);nz("bad");load(UID);h("413b8424"+imm(ROOTST+28));nz("bad")
    edi(TRUST);j("488d35","trust.dot");h("ba00000b00 4531d2");sc(257);h("413b8424"+imm(FIRST));nz("bad");store(LOCK)
    edi(LOCK);addr("rsi",ST);sc(5);zero()
    for off in (0,8,24):loadq(ROOTST+off);h("493b8424"+imm(ST+off));nz("bad")
    edi(LOCK);h("be06000000");sc(73);zero()
    put(COUNT,0);put(GAP,0);put(SYNC,0);cmp(RUN,7);nz("scan.start");put(SYNC,1);L("scan.start")
    addr("rdi",OLD);h("31c0 b9"+imm(P_N)+" f3aa")
    for i in range(1,EPOCHS+1):
        edi(LOCK);j("488d35","trust.epoch."+str(i));addr("rdx",PATHST);h("41ba00010000");sc(262)
        h("4883f8fe");z("trust.gap."+str(i));zero();cmp(GAP,0);nz("bad")
        j("488d05","trust.epoch."+str(i));storeq(NAMEPTR);call("policy.read");call("policy.validate");call("policy.advance")
        go("trust.next."+str(i))
        L("trust.gap."+str(i));put(GAP,1);L("trust.next."+str(i))
    cmp(RUN,5);z("trust.recover");cmp(RUN,6);z("trust.quarantine.cmd")
    j("488d05","trust.pending");storeq(NAMEPTR);call("policy.absent")
    cmp(RUN,2);z("trust.init");cmp(RUN,3);z("trust.update");cmp(COUNT,0);z("bad")
    cmp(RUN,4);z("trust.status");cmp(RUN,7);z("trust.sync")
    # Capture the signed manifest first. No release bytes interpreted as code.
    put(FD,4);put(LEN,MANIFEST);addr("rdi",MAN);h("4889f8");storeq(PTR);call("capture")
    # Exact artifact partition/profile, with only generation and signing ID
    # taken from the currently root-authorized delegation.
    for off,n in ((0,24),(32,48),(96,BODY-96)):
        addr("rsi",MAN+off);j("488d3d","expected."+str(off));h("b9"+imm(n)+" f3a6");nz("bad")
    loadq(MAN+24);h("493b8424"+imm(OLD+24));j("0f82","bad");h("493b8424"+imm(OLD+32));j("0f87","bad")
    for i in range(SLOTS):
        off=OLD+P_HEAD+i*P_SLOT
        cmp(off,1);nz("signer.next."+str(i));addr("rsi",MAN+80);addr("rdi",off+8);h("b910000000 f3a6");nz("signer.next."+str(i))
        addr("rcx",off+24);go("manifest.signature");L("signer.next."+str(i))
    go("bad")
    L("manifest.signature");addr("rdi",MAN+BODY);addr("rsi",MAN);h("ba"+imm(BODY));extcall(1);h("85c0");nz("bad")
    put(FD,3);put(LEN,N);addr("rdi",BUF);h("4889f8");storeq(PTR);call("capture")
    def digest(off,n,manifest_off):
        addr("rdi",BUF+off);h("be"+imm(n));addr("rdx",DIG);call("sha");zero()
        addr("rsi",DIG);addr("rdi",MAN+manifest_off);h("b920000000 f3a6");nz("bad")
    digest(0,N,48)
    for i,(_,_,off,n,_) in enumerate(records):digest(off,n,96+i*56+24)
    cmp(RUN,0);nz("execute")
    # Exact authenticated manifest bytes as machine-readable receipt.
    h("4531ed");L("emit");h("4489e8");addr("rsi",MAN);h("4801c6 ba"+imm(MANIFEST)+" 4429ea bf01000000");sc(1)
    h("4883f8fc");z("emit");h("4885c0");j("0f8e","bad");h("4101c5 4181fd"+imm(MANIFEST));nz("emit")
    h("31ff");go("exit")
    # Copy only the authenticated private snapshot. Seal before verifying the
    # actual memfd bytes again, so write/namespace races cannot swap the image.
    L("execute")
    # External test-only variant; released image has no stop or corruption hook.
    j("488d3d","release.name");h("be13000000");sc(319)
    h("4885c0");neg("io");store(EXECFD)
    # The cooperative trust lease remains held until execveat (CLOEXEC).
    edi(EXECFD);h("be0c000000 ba00000800");sc(292);h("4883f80c");nz("io")
    edi(EXECFD);sc(3);zero("io");put(EXECFD,12)
    addr("rsi",BUF);h("4989f1 41bd"+imm(N))
    L("write.release");h("4585ed");z("seal.release");edi(EXECFD);h("4c89ce 4489ea");sc(1)
    h("4883f8fc");z("write.release");h("4885c0");j("0f8e","io");h("4901c1 4129c5");go("write.release")
    L("seal.release")
    edi(EXECFD);h("be40010000");sc(91);zero("io")
    edi(EXECFD);h("be09040000 ba3f000000");sc(72);zero("io")
    edi(EXECFD);h("be0a040000 31d2");sc(72);h("83f83f");nz("io")
    load(EXECFD);store(FD);put(LEN,N);addr("rdi",BUF);h("4889f8");storeq(PTR);call("capture")
    digest(0,N,48)
    # Drop original artifact/manifest FDs and move the caller authorities
    # to precisely the R29-L ABI. Every other FD is closed or CLOEXEC.
    h("bf06000000 be03000000 31d2");sc(292);h("4883f803");nz("io")
    cmp(FIRST,9);z("launch.fds")
    for fd in (4,5,6):h("bf"+imm(fd));sc(3);zero("io")
    go("exec.release")
    L("launch.fds");h("bf07000000 be04000000 31d2");sc(292);h("4883f804");nz("io")
    h("bf08000000 be05000000 31d2");sc(292);h("4883f805");nz("io")
    for fd in (6,7,8):h("bf"+imm(fd));sc(3);zero("io")
    L("exec.release");h("31c0");storeq(ENV);edi(EXECFD);j("488d35","null")
    h("498d5710 4d8d9424"+imm(ENV)+" 41b800100000");sc(322);go("io")
    # Snapshot precisely LEN bytes from offset zero, reject nonregular FD,
    # short/extra input, syscall faults, and changed stat metadata.
    L("capture");edi(FD);addr("rsi",ST);sc(5);zero()
    load(ST+24);h("2500f00000 3d00800000");nz("bad")
    load(LEN);h("493b8424"+imm(ST+48));nz("bad");put(POS,0)
    L("pread");edi(FD);loadq(PTR);h("4889c6");load(POS);h("4801c6") # pread offset in r10d below
    load(POS);h("4189c2");load(LEN);h("412b8424"+imm(POS)+" 89c2");sc(17)
    h("4883f8fc");z("pread");h("4885c0");j("0f8e","bad");h("41018424"+imm(POS));load(POS);h("413b8424"+imm(LEN));j("0f87","bad");nz("pread")
    edi(FD);addr("rsi",DIG);h("ba01000000");load(LEN);h("4189c2");sc(17);zero()
    edi(FD);addr("rsi",POST);sc(5);zero()
    for off in (0,8,16,24,32,48,88,96,104,112):loadq(ST+off);h("493b8424"+imm(POST+off));nz("bad")
    h("c3")
    # Trust administration. A pending name is never silently ignored.
    L("trust.init");cmp(COUNT,0);nz("bad");go("trust.propose")
    L("trust.update");cmp(COUNT,0);z("bad")
    L("trust.propose");cmp(COUNT,EPOCHS);z("bad")
    put(FD,4);put(LEN,P_N);addr("rdi",NEW);h("4889f8");storeq(PTR);call("capture");call("policy.validate")
    h("bf3f000000");sc(95)
    edi(LOCK);j("488d35","trust.pending");h("bac1000a00 41ba80010000");sc(257);h("4885c0");neg("bad");store(FD)
    addr("rsi",NEW);h("4989f1 41bd"+imm(P_N))
    L("policy.write");h("4585ed");z("policy.write.done");edi(FD);h("4c89ce 4489ea");sc(1);h("4883f8fc");z("policy.write");h("4885c0");j("0f8e","bad");h("4901c1 4129c5");go("policy.write")
    L("policy.write.done");edi(FD);sc(74);zero();edi(FD);sc(3);zero()
    L("trust.recover");cmp(COUNT,EPOCHS);z("bad")
    j("488d05","trust.pending");storeq(NAMEPTR);put(SYNC,1);call("policy.read");call("policy.validate")
    # Exact staged record accepted under the still-held journal lease.
    for i in range(1,EPOCHS+1):
        cmp(COUNT,i-1);nz("publish.next."+str(i));j("4c8d15","trust.epoch."+str(i));go("policy.publish");L("publish.next."+str(i))
    go("bad")
    L("policy.publish");h("4d89d5") # r13 = target name
    # Recheck staged pathname identity and use no-replace atomic rename.
    call("policy.identity");edi(LOCK);j("488d35","trust.pending");load(LOCK);h("89c2 4d89ea 41b801000000");sc(316);zero()
    h("4c89e8");storeq(NAMEPTR);call("policy.identity");edi(LOCK);sc(74);zero()
    addr("rsi",NEW);h("4989f1 41bd"+imm(P_N));go("policy.emit")
    L("trust.quarantine.cmd");j("488d05","trust.quarantine");storeq(NAMEPTR);call("policy.absent")
    j("488d05","trust.pending");storeq(NAMEPTR);call("policy.stat");call("policy.identity")
    edi(LOCK);j("488d35","trust.pending");load(LOCK);h("89c2");j("4c8d15","trust.quarantine");h("41b801000000");sc(316);zero()
    j("488d05","trust.quarantine");storeq(NAMEPTR);call("policy.identity");edi(LOCK);sc(74);zero()
    j("4c8d0d","quarantine.ack");h("41bd"+imm(12));go("policy.emit")
    L("trust.sync");edi(LOCK);sc(74);zero()
    L("trust.status");addr("rsi",OLD);h("4989f1 41bd"+imm(P_N))
    L("policy.emit");h("4585ed");z("policy.done");h("bf01000000 4c89ce 4489ea");sc(1);h("4883f8fc");z("policy.emit");h("4885c0");j("0f8e","bad");h("4901c1 4129c5");go("policy.emit")
    L("policy.done");h("31ff");go("exit")
    L("policy.absent");edi(LOCK);loadq(NAMEPTR);h("4889c6");addr("rdx",ST);h("41ba00010000");sc(262);h("4883f8fe");nz("bad");h("c3")
    L("policy.stat");edi(LOCK);loadq(NAMEPTR);h("4889c6");addr("rdx",PATHST);h("41ba00010000");sc(262);zero()
    cmp(PATHST+24,0o100600);nz("bad");load(UID);h("413b8424"+imm(PATHST+28));nz("bad")
    h("4983bc24"+imm(PATHST+16)+"01");nz("bad");h("c3")
    L("policy.identity");edi(LOCK);loadq(NAMEPTR);h("4889c6");addr("rdx",ST);h("41ba00010000");sc(262);zero()
    for off in (0,8,16,24,32,48,88,96):loadq(PATHST+off);h("493b8424"+imm(ST+off));nz("bad")
    h("c3")
    L("policy.read");call("policy.stat");edi(LOCK);loadq(NAMEPTR);h("4889c6 ba00080a00 4531d2");sc(257);h("4885c0");neg("bad");store(FD)
    put(LEN,P_N);addr("rdi",NEW);h("4889f8");storeq(PTR);call("capture")
    for off in (0,8,16,24,32,48,88,96,104,112):loadq(PATHST+off);h("493b8424"+imm(ST+off));nz("bad")
    cmp(SYNC,0);z("policy.read.close");edi(FD);sc(74);zero()
    L("policy.read.close");edi(FD);sc(3);zero();h("c3")
    L("policy.advance");addr("rsi",NEW);addr("rdi",OLD);h("b9"+imm(P_N)+" f3a4 41ff8424"+imm(COUNT));h("c3")
    # Root signature and monotonic transition from the previous exact record.
    L("policy.validate");addr("rdi",NEW+P_BODY);addr("rsi",NEW);h("ba"+imm(P_BODY));j("488d0d","policy.root");h("4883ec08");extcall(1);h("4883c408 85c0");nz("bad")
    addr("rsi",NEW);j("488d3d","policy.magic");h("b908000000 f3a6");nz("bad")
    cmp(NEW+8,1);nz("bad");cmp(NEW+12,P_BODY);nz("bad")
    load(COUNT);h("ffc0 493b8424"+imm(NEW+16));nz("bad")
    h("4983bc24"+imm(NEW+72)+"00");nz("bad")
    loadq(NEW+24);h("4885c0");z("bad");h("493b8424"+imm(NEW+32));j("0f87","bad")
    cmp(COUNT,0);nz("policy.prev")
    for off in (24,32):h("4983bc24"+imm(NEW+off)+"01");nz("bad")
    addr("rsi",NEW+40);j("488d3d","policy.zero");h("b920000000 f3a6");nz("bad");go("policy.slots")
    L("policy.prev");loadq(NEW+24);h("493b8424"+imm(OLD+24));j("0f82","bad")
    loadq(NEW+32);h("493b8424"+imm(OLD+32));j("0f82","bad")
    addr("rdi",OLD);h("be"+imm(P_N));addr("rdx",DIG);call("sha");zero()
    addr("rsi",DIG);addr("rdi",NEW+40);h("b920000000 f3a6");nz("bad")
    L("policy.slots");put(ACTIVE,0)
    for i in range(SLOTS):
        n=NEW+P_HEAD+i*P_SLOT;o=OLD+P_HEAD+i*P_SLOT
        cmp(n,0);nz("policy.slot.nonempty."+str(i))
        cmp(o,0);nz("bad")
        addr("rsi",n);j("488d3d","policy.zero");h("b9"+imm(P_SLOT)+" f3a6");nz("bad");go("policy.slot.done."+str(i))
        L("policy.slot.nonempty."+str(i));cmp(n,1);nz("policy.slot.revoked."+str(i));h("41ff8424"+imm(ACTIVE));go("policy.slot.common."+str(i))
        L("policy.slot.revoked."+str(i));cmp(n,2);nz("bad");cmp(o,0);z("bad")
        L("policy.slot.common."+str(i));cmp(n+4,0);nz("bad")
        addr("rsi",n+24);j("488d3d","policy.zero");h("b920000000 f3a6");z("bad")
        addr("rdi",n+24);h("be20000000");addr("rdx",DIG);call("sha");zero();addr("rsi",DIG);addr("rdi",n+8);h("b910000000 f3a6");nz("bad")
        cmp(o,0);z("policy.slot.unique."+str(i));cmp(o,2);nz("policy.slot.same."+str(i));cmp(n,2);nz("bad")
        L("policy.slot.same."+str(i));addr("rsi",n+8);addr("rdi",o+8);h("b930000000 f3a6");nz("bad")
        L("policy.slot.unique."+str(i))
        for k in range(i):
            prev=NEW+P_HEAD+k*P_SLOT;cmp(prev,0);z("policy.unique."+str(i)+"."+str(k))
            addr("rsi",n+8);addr("rdi",prev+8);h("b910000000 f3a6");z("bad");L("policy.unique."+str(i)+"."+str(k))
        L("policy.slot.done."+str(i))
    cmp(ACTIVE,0);z("bad");h("c3")
    L("bad");h("bf01000000");go("exit");L("io");h("bf04000000");L("exit");sc(60);h("0f0b")
    strings(a,L);L("release.name");a.b.extend(b"pz-authenticated-release\0");L("null");a.b.extend(b"\0")
    L("policy.root");a.b.extend(ROOT_PUB);L("policy.magic");a.b.extend(b"PZTRUST1");L("policy.zero");a.b.extend(bytes(56));L("quarantine.ack");a.b.extend(b"QUARANTINED\n")
    for off,n in ((0,24),(32,48),(96,BODY-96)):L("expected."+str(off));a.b.extend(body[off:off+n])
    L("sha");a.b.extend(sha_native())
    for n,v in (("trust.dot","."),("trust.pending",".distribution.pending"),("trust.quarantine",".distribution.quarantine")):L(n);a.b.extend(v.encode()+b"\0")
    for i in range(1,EPOCHS+1):L("trust.epoch."+str(i));a.b.extend((".distribution."+str(i)).encode()+b"\0")
    return dynamic_elf(bytearray(a.finish()),ext)
if __name__=="__main__":
    p=Path(sys.argv[1]);b=layout();p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
