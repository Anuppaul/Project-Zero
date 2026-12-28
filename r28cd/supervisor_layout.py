"""LAB ONLY literal native bounded resource supervisor; external byte layout only."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
sys.path.insert(0,str(ROOT/"r28k"))
from catalog import sha_body
PIN="9e38fc8bf1aff3d55b112dc8c5c9b4948628a89b8c0a62edd3ec49a64bdf8e97"
MODES=[
 ("cpu-soft","cpu-soft",6000),("short-inspect","short-inspect",2000),("short","short",2000),
 ("cpu-hard","cpu-hard",6000),("stderr","stderr",2000),("oversize","oversize",2000),
 ("late-reap","late-reap",250),("success","success",2000),("wall","wall",250),("empty","empty",2000)]
def layout():
    guard=(ROOT/"r28cd/dbes-lab-worker").read_bytes()
    assert len(guard)==2086 and hashlib.sha256(guard).hexdigest()==PIN
    sha=sha_body();assert hashlib.sha256(sha).hexdigest()=="e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000"
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);jb=lambda l:j("0f82",l);ja=lambda l:j("0f87",l);jae=lambda l:j("0f83",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l):h("4885c0");nz(l)
    def error(l):h("4885c0");neg(l)
    def put(o,v):h("41c78424"+imm(o)+imm(v))
    def store(o):h("41898424"+imm(o))
    def load(o):h("418b8424"+imm(o))
    def cmp(o,v):h("4181bc24"+imm(o)+imm(v))
    def storeq(o):h("49898424"+imm(o))
    def loadq(o):h("498b8424"+imm(o))
    def edi(o):h("418bbc24"+imm(o))
    def addr(reg,o):h({"rsi":"498db424","rdi":"498dbc24","rdx":"498d9424","rax":"498d8424","r10":"4d8d9424"}[reg]+imm(o))
    def stat(fd):edi(fd);addr("rsi",ST);sc(5);zero("io")
    EXE,OUT,ERR,PID,PARENT,MODE,MS,STATUS,RESULT,COUNT=range(0,40,4)
    START,DEAD,ENDED,TIME,SLEEP,ST,ACT,ARGV,ENV,HEADER,PAY=40,48,56,72,88,112,256,288,312,512,640
    # Private stack frame; touch only metadata, later exact payload read.
    h("4989e7 4881ec00001100 4989e4 fc 4c89e7 31c0 b950000000 f348ab")
    h("49833f02");nz("usage")
    for i,(name,child,ms) in enumerate(MODES):
        h("498b7710");j("488d3d","arg."+str(i));h("b9"+imm(len(name)+1)+" f3a6");nz("next."+str(i))
        put(MODE,i);put(MS,ms);j("488d05","child."+str(i));storeq(320);go("admit");L("next."+str(i))
    go("usage");L("admit")
    for fd in range(6):
        h("bf"+imm(fd)+" be01000000 31d2");sc(72);error("usage")
    call("out.check")
    h("bf06000000 beffffffff 31d2");sc(436);zero("io")
    # Default SIGCHLD, preventing inherited SIG_IGN / SA_NOCLDWAIT.
    h("bf11000000");addr("rsi",ACT);h("31d2 41ba08000000");sc(13);zero("io")
    sc(39);store(PARENT)
    # 5 ms relative sleep, used only between nonblocking waits.
    put(SLEEP+8,5000000)
    # Seal exact embedded resource guard; no executable pathname dependency.
    j("488d3d","guard.name");h("be13000000");sc(319);error("io");store(EXE)
    edi(EXE);j("488d35","guard");h("ba"+imm(len(guard)));call("write")
    edi(EXE);h("be40010000");sc(91);zero("io")
    edi(EXE);call("seal")
    edi(EXE);addr("rsi",PAY);h("ba"+imm(len(guard))+" 4531d2");sc(17);h("3d"+imm(len(guard)));nz("io")
    j("488d35","guard");addr("rdi",PAY);h("b9"+imm(len(guard))+" f3a6");nz("io")
    edi(EXE);addr("rsi",PAY);h("ba01000000 41ba"+imm(len(guard)));sc(17);zero("io")
    for name,off in (("out.name",OUT),("err.name",ERR)):
        j("488d3d",name);h("be0b000000");sc(319);error("io");store(off)
    # Deadline starts immediately before owned child creation.
    call("now");error("io");storeq(START);load(MS);h("4869c040420f00 49038424"+imm(START));storeq(DEAD)
    sc(57);error("io");h("4885c0");z("child");store(PID)
    # Parent and child both establish owned process group before exec.
    edi(PID);h("89fe");sc(109);h("4885c0");z("wait")
    edi(PID);sc(121);h("413b8424"+imm(PID));nz("abort")
    L("wait");call("reap");h("4885c0");neg("wait.error");nz("done")
    call("now");error("abort");h("493b8424"+imm(DEAD));jae("timeout")
    call("sleep");go("wait")
    L("wait.error");h("4883f8fc");z("wait");go("abort")
    L("done");put(PID,0);call("now");error("io");storeq(ENDED);h("493b8424"+imm(DEAD));jae("late")
    cmp(STATUS,0);nz("nonzero");put(RESULT,0);go("capture")
    L("late");put(RESULT,2);go("capture")
    L("nonzero");put(RESULT,1);go("capture")
    L("timeout");put(RESULT,2);call("kill.group");call("bounded.reap");call("now");error("io");storeq(ENDED);go("capture")
    L("abort");call("kill.direct");call("bounded.reap");go("io")
    # Child sets process group and parent-death signal before fixed exec.
    L("child");h("31ff31f6");sc(109);zero("child.bad")
    h("bf01000000 be09000000 31d2 4531d2 4531c0");sc(157);zero("child.bad")
    sc(110);h("413b8424"+imm(PARENT));nz("child.bad")
    edi(OUT);h("be01000000 31d2");sc(292);h("83f801");nz("child.bad")
    edi(ERR);h("be02000000 31d2");sc(292);h("83f802");nz("child.bad")
    j("488d05","argv0");storeq(ARGV);loadq(320);storeq(ARGV+8)
    # argv[2] and env[0] already zero.
    edi(EXE);j("488d35","empty");addr("rdx",ARGV);addr("r10",ENV);h("41b800100000");sc(322)
    L("child.bad");h("bf46000000");go("exit")
    # After reaping, seal both private output spools before observing sizes.
    L("capture");edi(OUT);call("seal");edi(ERR);call("seal")
    stat(OUT);loadq(ST+48);h("483d00004000");ja("io");storeq(HEADER+32)
    stat(ERR);loadq(ST+48);h("483d00004000");ja("io");storeq(HEADER+40)
    cmp(RESULT,0);nz("no.payload")
    loadq(HEADER+40);h("4885c0");nz("invalid")
    loadq(HEADER+32);h("4885c0");z("invalid");h("483d00001000");ja("invalid")
    cmp(MODE,1);nz("not.inspect");h("83f850");nz("invalid")
    L("not.inspect");cmp(MODE,2);nz("payload.ok");h("3dc8020000");nz("invalid")
    L("payload.ok");storeq(HEADER+48)
    edi(OUT);addr("rsi",PAY);load(HEADER+48);h("89c2 4531d2");sc(17);h("413b8424"+imm(HEADER+48));nz("io")
    go("header")
    L("invalid");put(RESULT,3)
    L("no.payload");put(HEADER+48,0);put(HEADER+52,0)
    L("header")
    j("488d35","magic");addr("rdi",HEADER);h("b908000000 f3a4")
    put(HEADER+8,1);put(HEADER+12,128)
    for src,dst in ((MODE,16),(RESULT,20),(STATUS,24),(MS,28)):
        load(src);store(HEADER+dst)
    loadq(ENDED);h("492b8424"+imm(START));storeq(HEADER+56)
    j("488d35","guard.pin");addr("rdi",HEADER+64);h("b920000000 f3a4")
    addr("rdi",PAY);load(HEADER+48);h("89c6");addr("rdx",HEADER+96);call("sha");zero("io")
    # Header hash covers header incl payload hash; avoids SHA 1MiB input cap.
    addr("rdi",HEADER);h("be80000000");addr("rdx",PAY);load(HEADER+48);h("4801c2");call("sha");zero("io")
    call("out.check")
    h("bf01000000");addr("rsi",HEADER);load(HEADER+48);h("8d90a0000000");call("deliver")
    cmp(RESULT,0);z("success");cmp(RESULT,2);z("deadline.exit");h("bf0a000000");go("exit")
    L("success");h("31ff");go("exit")
    L("deadline.exit");h("bf0b000000");go("exit")
    # Helpers
    L("out.check");h("bf01000000 be03000000 31d2");sc(72);error("usage")
    h("a9004c0000");nz("usage");h("83e003");z("usage");h("83f803");z("usage")
    h("bf01000000");addr("rsi",ST);sc(5);zero("usage")
    cmp(ST+24,0o100600);nz("usage");h("4983bc24"+imm(ST+16)+"01");nz("usage")
    h("4983bc24"+imm(ST+48)+"00");nz("usage")
    sc(107);h("413b8424"+imm(ST+28));nz("usage")
    h("bf01000000 31f6 ba01000000");sc(8);zero("usage");h("c3")
    L("seal");h("89fb be09040000 ba3f000000");sc(72);zero("io");h("89df be0a040000 31d2");sc(72);h("83f83f");nz("io");h("c3")
    L("now");h("bf01000000");addr("rsi",TIME);sc(228);h("4885c0");nz("now.bad")
    loadq(TIME);h("4869c000ca9a3b 49038424"+imm(TIME+8)+" c3")
    L("now.bad");h("48c7c0ffffffff c3")
    L("sleep");addr("rdi",SLEEP);h("31f6");sc(35);h("c3")
    L("reap");edi(PID);addr("rsi",STATUS);h("ba01000000 4531d2");sc(61);h("c3")
    L("kill.group");edi(PID);h("f7df be09000000");sc(62);h("4885c0");z("kill.done")
    L("kill.direct");edi(PID);h("be09000000");sc(62)
    L("kill.done");h("c3")
    L("bounded.reap");put(COUNT,400)
    L("cleanup.loop");call("reap");h("4885c0");neg("cleanup.error");nz("cleanup.done")
    L("cleanup.sleep");call("sleep");h("41ff8c24"+imm(COUNT));nz("cleanup.loop");go("io")
    L("cleanup.error");h("4883f8fc");z("cleanup.sleep");go("io")
    L("cleanup.done");put(PID,0);h("c3")
    # Writes with short-write/EINTR loop. Setup and delivery codes distinct.
    L("write");h("31db");go("write.enter")
    L("deliver");h("bb01000000")
    L("write.enter");h("4189f8 4989f1 4189d5")
    L("write.loop");h("4585ed");z("write.ok")
    h("4489c7 4c89ce 4489ea");sc(1);h("4883f8fc");z("write.loop")
    h("4885c0");j("0f8e","write.fail");h("4901c1 4129c5");go("write.loop")
    L("write.ok");h("c3")
    L("write.fail");h("85db");z("io");h("bf0e000000");go("exit")
    L("usage");h("bf01000000");go("exit")
    L("io");h("bf03000000")
    L("exit");sc(60);h("0f0b")
    L("sha");a.b.extend(sha)
    for n,b in (("guard.name",b"pz-resource-lab-worker\0"),("out.name",b"pz-resource-lab-out\0"),("err.name",b"pz-resource-lab-err\0"),("argv0",b"dbes-lab-worker\0"),("empty",b"\0"),("magic",b"PZRSLAB1"),("guard.pin",bytes.fromhex(PIN))):
        L(n);a.b.extend(b)
    for i,(name,child,_) in enumerate(MODES):
        L("arg."+str(i));a.b.extend(name.encode()+b"\0");L("child."+str(i));a.b.extend(child.encode()+b"\0")
    L("guard");a.b.extend(guard)
    return elf(a.finish())
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=out/"dbes-lab-supervisor";p.write_bytes(b);p.chmod(0o755);(out/"dbes-lab-supervisor.hex").write_text(b.hex(" ")+"\n")
    print(len(b),hashlib.sha256(b).hexdigest())
