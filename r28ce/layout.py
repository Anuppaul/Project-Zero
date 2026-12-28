"""External literal byte layout: independent PZRSUP01 verifier."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
sys.path.insert(0,str(ROOT/"r28k"))
from catalog import sha_body
PIN="eb1c379a4588de528942d87732fd8fc4f5ba30bacde0ea65f39f3d4f8375dc4d"
MODES=("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout")
def layout():
    sha=sha_body();assert hashlib.sha256(sha).hexdigest()=="e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000"
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);jb=lambda l:j("0f82",l);ja=lambda l:j("0f87",l);jae=lambda l:j("0f83",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def put(o,v):h("41c78424"+imm(o)+imm(v))
    def load(o):h("418b8424"+imm(o))
    def loadq(o):h("498b8424"+imm(o))
    def store(o):h("41898424"+imm(o))
    def cmp(o,v):h("4181bc24"+imm(o)+imm(v))
    def cmpq(o,v):h("4981bc24"+imm(o)+imm(v))
    def addr(reg,o):h({"rsi":"498db424","rdi":"498dbc24","rdx":"498d9424","rax":"498d8424"}[reg]+imm(o))
    def neq(o,v):cmp(o,v);nz("bad")
    ST,SIZE,MODE,EXIT,VALID,DIGEST,TAIL,B=0,144,152,156,160,176,208,256
    M,O,W,D,N,E,P,T,G,S=B+16,B+20,B+24,B+28,B+32,B+40,B+48,B+56,B+64,B+96
    h("4989e7 4881ec00001100 4989e4 fc")
    h("49833f03");nz("usage")
    for i,name in enumerate(MODES):
        h("498b7710");j("488d3d","arg."+str(i));h("b9"+imm(len(name)+1)+" f3a6");nz("next."+str(i))
        put(MODE,i);go("exitarg");L("next."+str(i))
    go("usage");L("exitarg")
    for code in (0,10,11):
        h("498b7718");j("488d3d","exit."+str(code));h("b9"+imm(len(str(code))+1)+" f3a6");nz("next.exit."+str(code))
        put(EXIT,code);go("read");L("next.exit."+str(code))
    go("usage")
    # Regular FD0 only, fixed bounded pread; never execute receipt payload.
    L("read");h("31ff");addr("rsi",ST);sc(5);h("4885c0");nz("io")
    load(ST+24);h("2500f00000 3d00800000");nz("usage")
    loadq(ST+48);h("483da0000000");jb("bad");h("483da0001000");ja("bad");store(SIZE)
    h("31ff");addr("rsi",B);load(SIZE);h("89c2 4531d2");sc(17);h("4885c0");neg("io");h("413b8424"+imm(SIZE));nz("bad")
    h("31ff");addr("rsi",TAIL);h("ba01000000");load(SIZE);h("4189c2");sc(17);h("4885c0");neg("io");nz("bad")
    # Fixed header and caller-observed selector.
    addr("rsi",B);j("488d3d","magic");h("b908000000 f3a6");nz("bad")
    neq(B+8,1);neq(B+12,128)
    load(MODE);h("413b8424"+imm(M));nz("bad")
    cmp(MODE,6);z("short.dead");neq(D,2000);go("deadline.ok")
    L("short.dead");neq(D,250);L("deadline.ok")
    # Counts depend on bounded captured spools and maximum SHA input.
    for off in (N,E):cmpq(off,4194304);ja("bad")
    cmpq(P,1048576);ja("bad");load(P);h("05a0000000 413b8424"+imm(SIZE));nz("bad")
    # Raw wait: exited (low byte exactly zero), or signaled (1..64 + optional core bit).
    load(W);h("3dffff0000");ja("bad");h("a87f");nz("signal")
    h("a8ff");nz("bad");go("wait.ok")
    L("signal");h("3dff000000");ja("bad");h("83e07f 83f840");ja("bad")
    L("wait.ok")
    # Pin guard identity independently of receipt hashes.
    addr("rsi",G);j("488d3d","guard.pin");h("b920000000 f3a6");nz("bad")
    # SHA of payload and header; exact frame checked above.
    addr("rdi",B+128);load(P);h("89c6");addr("rdx",DIGEST);call("sha");h("4885c0");nz("io")
    addr("rsi",DIGEST);addr("rdi",S);h("b920000000 f3a6");nz("bad")
    addr("rdi",B);h("be80000000");addr("rdx",DIGEST);call("sha");h("4885c0");nz("io")
    addr("rdi",B+128);load(P);h("4801c7");addr("rsi",DIGEST);h("b920000000 f3a6");nz("bad")
    # Determine whether captured output satisfies frozen supervisor size/stderr rule.
    put(VALID,0);cmpq(E,0);nz("valid.done");cmpq(N,0);z("valid.done");cmpq(N,1048576);ja("valid.done")
    cmp(MODE,1);nz("not.inspect");cmpq(N,80);nz("valid.done")
    L("not.inspect");cmp(MODE,2);nz("valid.yes");cmpq(N,712);nz("valid.done")
    L("valid.yes");put(VALID,1);L("valid.done")
    # Deadline comparison unsigned (u64 elapsed); no overflow in constant multiplication.
    load(D);h("4869c040420f00");h("49398424"+imm(T))
    cmp(O,2);z("timeout")
    # CMP above clobbers flags; compare elapsed again.
    load(D);h("4869c040420f00 49398424"+imm(T));jae("bad")
    cmp(O,0);z("success");cmp(O,1);z("failure");cmp(O,3);z("invalid");go("bad")
    L("timeout");load(D);h("4869c040420f00 49398424"+imm(T));jb("bad")
    cmpq(P,0);nz("bad");neq(EXIT,11);go("ok")
    L("success");neq(W,0);neq(VALID,1);neq(EXIT,0);loadq(N);h("493b8424"+imm(P));nz("bad");go("ok")
    L("failure");cmp(W,0);z("bad");go("negative")
    L("invalid");neq(W,0);neq(VALID,0)
    L("negative");cmpq(P,0);nz("bad");neq(EXIT,10)
    # Only the exact already-verified buffer reaches publication. FD3 is the
    # caller's private directory capability. Fixed names; no path arguments.
    L("ok")
    F,UID,CLEAN,DEV,INO,SCRATCH=164,168,172,216,224,0x102000
    def fd():h("418bbc24"+imm(F))
    def fail(l):h("4885c0");nz(l)
    h("bf03000000");addr("rsi",ST);sc(5);fail("usage")
    cmp(ST+24,0o40700);nz("usage")
    sc(107);store(UID);h("413b8424"+imm(ST+28));nz("usage")
    h("bf03000000 be03000000 31d2");sc(72);h("4885c0");neg("usage")
    h("a900002000");nz("usage") # reject O_PATH directory descriptors
    h("bf04000000 beffffffff 31d2");sc(436);fail("preio")
    h("bf3f000000");sc(95) # umask(077)
    h("bf03000000");j("488d35","stage.name");h("bac2000a00 41ba80010000");sc(257)
    h("4883f8ef");z("collision");h("4885c0");neg("preio");store(F)
    fd();addr("rsi",ST);sc(5);fail("uncertain")
    loadq(ST);h("49898424"+imm(DEV));loadq(ST+8);h("49898424"+imm(INO))
    cmp(ST+24,0o100600);nz("cleanup.io");cmpq(ST+16,1);nz("cleanup.io");cmpq(ST+48,0);nz("cleanup.io")
    load(UID);h("413b8424"+imm(ST+28));nz("cleanup.io")
    # Short-write loop; no externally writable stage descriptor.
    addr("rsi",B);h("4989f1");load(SIZE);h("4189c5")
    L("publish.write");h("4585ed");z("publish.sync")
    fd();h("4c89ce 4489ea");sc(1);h("4883f8fc");z("publish.write")
    h("4885c0");j("0f8e","cleanup.io");h("4901c1 4129c5");go("publish.write")
    L("publish.sync");fd();sc(74);fail("cleanup.io")
    # Exact chunk-by-chunk reread from own staged inode, plus EOF check.
    h("4531f6")
    L("readback.loop");load(SIZE);h("4c29f0");z("readback.eof")
    h("4189c5 4181fd00100000");jb("readback.amount");h("41bd00100000")
    L("readback.amount");fd();addr("rsi",SCRATCH);h("4489ea 4d89f2");sc(17)
    h("4883f8fc");z("readback.amount");h("4439e8");nz("cleanup.io")
    addr("rdi",B);h("4c01f7");addr("rsi",SCRATCH);h("4489e9 f3a6");nz("cleanup.io")
    h("4d01ee");go("readback.loop")
    L("readback.eof");fd();addr("rsi",TAIL);h("ba01000000");load(SIZE);h("4189c2");sc(17);fail("cleanup.io")
    call("stage.identity");load(SIZE);h("493b8424"+imm(ST+48));nz("cleanup.io")
    # Atomic publication, never replace an existing name.
    h("bf03000000");j("488d35","stage.name");h("ba03000000");j("4c8d15","final.name");h("41b801000000");sc(316)
    h("4883f8ef");z("cleanup.collision");h("4885c0");nz("cleanup.io")
    # Rename is commit point. Directory fsync failure cannot be called rollback.
    h("bf03000000");sc(74);fail("postcommit")
    h("31ff");go("exit")
    L("cleanup.collision");put(CLEAN,4);go("cleanup")
    L("cleanup.io");put(CLEAN,5)
    L("cleanup");call("stage.identity")
    h("bf03000000");j("488d35","stage.name");h("31d2");sc(263);fail("uncertain")
    h("bf03000000");sc(74);fail("uncertain")
    h("418bbc24"+imm(CLEAN));go("exit")
    # Do not remove a pathname that no longer identifies our original inode.
    L("stage.identity");h("bf03000000");j("488d35","stage.name");addr("rdx",ST);h("41ba00010000");sc(262);fail("uncertain")
    loadq(DEV);h("493b8424"+imm(ST));nz("uncertain")
    loadq(INO);h("493b8424"+imm(ST+8));nz("uncertain")
    cmp(ST+24,0o100600);nz("uncertain");cmpq(ST+16,1);nz("uncertain")
    load(UID);h("413b8424"+imm(ST+28));nz("uncertain");h("c3")
    L("collision");h("bf04000000");go("exit")
    L("preio");h("bf05000000");go("exit")
    L("postcommit");h("bf06000000");go("exit")
    L("uncertain");h("bf07000000");go("exit")
    L("usage");h("bf01000000");go("exit")
    L("bad");h("bf02000000");go("exit")
    L("io");h("bf03000000")
    L("exit");sc(60);h("0f0b")
    L("sha");a.b.extend(sha)
    L("magic");a.b.extend(b"PZRSUP01")
    L("stage.name");a.b.extend(b".pz-receipt.stage\0")
    L("final.name");a.b.extend(b"receipt.pzrsup\0")
    L("guard.pin");a.b.extend(bytes.fromhex(PIN))
    for i,name in enumerate(MODES):L("arg."+str(i));a.b.extend(name.encode()+b"\0")
    for code in (0,10,11):L("exit."+str(code));a.b.extend(str(code).encode()+b"\0")
    return elf(a.finish())
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=out/"dbes-receipt-publish";p.write_bytes(b);p.chmod(0o755);(out/"dbes-receipt-publish.hex").write_text(b.hex(" ")+"\n")
    print(len(b),hashlib.sha256(b).hexdigest())
