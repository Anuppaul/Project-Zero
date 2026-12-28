"""External literal packing: bounded recovery inventory under independent OFD lease."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
NAMES=(".pz-guardian.intent",".pz-supervised.capture",".pz-receipt.stage","receipt.pzrsup",".pz-guardian.intent.quarantine",".pz-supervised.capture.quarantine",".pz-receipt.stage.quarantine")
SIZE=624
def layout():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);jb=lambda l:j("0f82",l);ja=lambda l:j("0f87",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l):h("4885c0");nz(l)
    def put(o,v):h("41c78424"+imm(o)+imm(v))
    def load(o):h("418b8424"+imm(o))
    def loadq(o):h("498b8424"+imm(o))
    def store(o):h("41898424"+imm(o))
    def storeq(o):h("49898424"+imm(o))
    def cmp(o,v):h("4181bc24"+imm(o)+imm(v))
    def cmpq(o,v):h("4981bc24"+imm(o)+imm(v))
    def addr(reg,o):h({"rdi":"498dbc24","rsi":"498db424","rdx":"498d9424","rax":"498d8424"}[reg]+imm(o))
    ST,UID,DEV,INO,LOCK,ACTION,BUF0,BUF1=0,144,152,160,168,172,256,1024
    h("4989e7 4881ec00080000 4989e4 fc")
    h("49833f02");nz("owner.arg")
    h("498b7710");j("488d3d","snapshot.arg");h("b909000000 f3a6");nz("usage");put(ACTION,0);go("admit")
    L("owner.arg");h("49833f03");nz("usage")
    h("498b7710");j("488d3d","reconcile.arg");h("b90a000000 f3a6");nz("usage")
    h("498b7718");j("488d3d","owner.ack");h("b9"+imm(len("owner-verified-quiescent")+1)+" f3a6");nz("usage");put(ACTION,1)
    L("admit");sc(107);store(UID)
    # Output only to a writable FIFO/pipe, not a caller-supplied regular file.
    h("bf01000000");addr("rsi",ST);sc(5);zero("usage")
    load(ST+24);h("2500f00000 3d00100000");nz("usage")
    h("bf01000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("83e003 83f801");nz("usage")
    h("bf03000000");addr("rsi",ST);sc(5);zero("usage");cmp(ST+24,0o40700);nz("usage")
    load(UID);h("413b8424"+imm(ST+28));nz("usage")
    loadq(ST);storeq(DEV);loadq(ST+8);storeq(INO)
    h("bf03000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    h("bf04000000 beffffffff 31d2");sc(436);zero("io")
    h("bf03000000");j("488d35","dot");h("ba00000b00 4531d2");sc(257);h("4885c0");neg("lease.error");store(LOCK)
    call("dir.identity")
    load(LOCK);h("89c7 be06000000");sc(73);h("4883f8f5");z("busy");zero("lease.error")
    call("sample0")
    cmp(ACTION,0);z("second");h("bf03000000");sc(74);zero("sync.error")
    L("second");call("sample1");call("dir.identity")
    addr("rsi",BUF0);addr("rdi",BUF1);h("b9"+imm(SIZE)+" f3a6");nz("changed")
    h("bf01000000");addr("rsi",BUF0);h("ba"+imm(SIZE));sc(1);h("3d"+imm(SIZE));nz("output.error")
    h("31ff");go("exit")
    L("dir.identity");load(LOCK);h("89c7");addr("rsi",ST);sc(5);zero("lease.error")
    loadq(DEV);h("493b8424"+imm(ST));nz("lease.error")
    loadq(INO);h("493b8424"+imm(ST+8));nz("lease.error")
    cmp(ST+24,0o40700);nz("lease.error");load(UID);h("413b8424"+imm(ST+28));nz("lease.error");h("c3")
    for k,B in enumerate((BUF0,BUF1)):
        L("sample"+str(k));addr("rdi",B);h("31c0 b9"+imm(SIZE//8)+" f348ab")
        j("488d35","magic");addr("rdi",B);h("b908000000 f3a4")
        put(B+8,1);put(B+12,SIZE);load(ACTION);store(B+16)
        loadq(DEV);storeq(B+32);loadq(INO);storeq(B+40);load(UID);store(B+48);put(B+52,len(NAMES))
        for i,n in enumerate(NAMES):
            tag=str(k)+"."+str(i);E=B+64+i*80
            h("bf03000000");j("488d35","name."+str(i));addr("rdx",ST);h("41ba00010000");sc(262)
            h("4883f8fe");z("done."+tag);zero("lookup.error")
            h("41818c24"+imm(B+24)+imm(1<<i));put(E,1)
            for src,dst in ((24,4),(28,32),(32,36)):
                load(ST+src);store(E+dst)
            for src,dst in ((0,8),(8,16),(16,24),(48,40),(88,48),(96,56),(104,64),(112,72)):
                loadq(ST+src);storeq(E+dst)
            cmp(ST+24,0o100600);nz("unsafe."+tag);cmpq(ST+16,1);nz("unsafe."+tag)
            load(UID);h("413b8424"+imm(ST+28));nz("unsafe."+tag)
            if i==0:cmpq(ST+48,128);nz("unsafe."+tag)
            else:
                cmpq(ST+48,1048736);ja("unsafe."+tag)
                if i==3:cmpq(ST+48,160);jb("unsafe."+tag)
            go("done."+tag)
            L("unsafe."+tag);put(E,2);h("41818c24"+imm(B+28)+imm(1<<i))
            L("done."+tag)
        # Precedence: unsafe > intent > capture/stage > final > clear.
        cmp(B+28,0);z("safe."+str(k));put(B+20,4);go("class.done."+str(k))
        L("safe."+str(k));load(B+24);h("a901000000");z("no.intent."+str(k));put(B+20,3);go("class.done."+str(k))
        L("no.intent."+str(k));h("a906000000");z("no.stale."+str(k));put(B+20,2);go("class.done."+str(k))
        L("no.stale."+str(k));h("a908000000");z("class.done."+str(k));put(B+20,1)
        L("class.done."+str(k));h("c3")
    for n,c in (("usage",1),("busy",40),("lease.error",41),("io",42),("lookup.error",43),("sync.error",44),("changed",45),("output.error",46)):
        L(n);h("bf"+imm(c));go("exit")
    L("exit");sc(60);h("0f0b")
    for n,s in (("magic",b"PZRECST1"),("snapshot.arg",b"snapshot\0"),("reconcile.arg",b"reconcile\0"),("owner.ack",b"owner-verified-quiescent\0"),("dot",b".\0")):L(n);a.b.extend(s)
    for i,n in enumerate(NAMES):L("name."+str(i));a.b.extend(n.encode()+b"\0")
    return elf(a.finish())
if __name__=="__main__":
    d=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=d/"dbes-recovery-state";p.write_bytes(b);p.chmod(0o755);p.with_suffix(".hex").write_text(b.hex(" ")+"\n");print(len(b),hashlib.sha256(b).hexdigest())
