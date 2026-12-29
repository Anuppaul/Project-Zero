"""Literal-byte authenticated snapshot verifier and sealed execution gate."""
import hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"r29m"))
from manifest import ROOT,N,PUB,BODY,MANIFEST,profile,sha_native
from dynamic_elf import dynamic_elf
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
from selector_layout import select,strings
def layout(probe=None):
    assert probe in (None,"stop-after-auth","corrupt-before-seal")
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
    ST,POST,DIG,MAN,BUF=32,176,320,384,1024
    assert ST+144<=POST and POST+144<=DIG and DIG+32<=MAN and MAN+MANIFEST<=EXECFD and EXECFD+4<=ENV and ENV+8<=BUF and BUF+N<=0x95000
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
    # Capture the signed manifest first. No release bytes interpreted as code.
    put(FD,4);put(LEN,MANIFEST);addr("rdi",MAN);h("4889f8");storeq(PTR);call("capture")
    extcall(0);h("85c0");neg("bad")
    addr("rdi",MAN+BODY);addr("rsi",MAN);h("ba"+imm(BODY));j("488d0d","public");extcall(1);h("85c0");nz("bad")
    # Exact frozen release generation and lab profile, even if someone
    # re-signs a semantically different record using the public test key.
    addr("rsi",MAN);j("488d3d","expected");h("b9"+imm(BODY)+" f3a6");nz("bad")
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
    if probe=="stop-after-auth":
        sc(39);h("89c7 be13000000");sc(62);zero("io")
    j("488d3d","release.name");h("be13000000");sc(319)
    h("413b8424"+imm(FIRST));nz("io")
    # Distinct CLOEXEC candidate slot, separated from checker/admission FDs.
    edi(FIRST);h("be0a000000 ba00000800");sc(292);h("4883f80a");nz("io")
    edi(FIRST);sc(3);zero("io");put(EXECFD,10)
    addr("rsi",BUF);h("4989f1 41bd"+imm(N))
    L("write.release");h("4585ed");z("seal.release");edi(EXECFD);h("4c89ce 4489ea");sc(1)
    h("4883f8fc");z("write.release");h("4885c0");j("0f8e","io");h("4901c1 4129c5");go("write.release")
    L("seal.release")
    if probe=="corrupt-before-seal":
        # Test-only pwrite of a zero ELF magic byte, before all seals.
        edi(EXECFD);addr("rsi",ENV);h("49c78424"+imm(ENV)+"00000000 ba01000000 4531d2");sc(18);h("4883f801");nz("io")
    edi(EXECFD);h("be40010000");sc(91);zero("io")
    edi(EXECFD);h("be09040000 ba3f000000");sc(72);zero("io")
    edi(EXECFD);h("be0a040000 31d2");sc(72);h("83f83f");nz("io")
    load(EXECFD);store(FD);put(LEN,N);addr("rdi",BUF);h("4889f8");storeq(PTR);call("capture")
    digest(0,N,48)
    # Drop original artifact/manifest FDs and move the caller authorities
    # to precisely the R29-L ABI. Every other FD is closed or CLOEXEC.
    h("bf05000000 be03000000 31d2");sc(292);h("4883f803");nz("io")
    cmp(FIRST,8);z("launch.fds")
    h("bf04000000");sc(3);zero("io");h("bf05000000");sc(3);zero("io");go("exec.release")
    L("launch.fds");h("bf06000000 be04000000 31d2");sc(292);h("4883f804");nz("io")
    h("bf07000000 be05000000 31d2");sc(292);h("4883f805");nz("io")
    h("bf06000000");sc(3);zero("io");h("bf07000000");sc(3);zero("io")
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
    L("bad");h("bf01000000");go("exit");L("io");h("bf04000000");L("exit");sc(60);h("0f0b")
    strings(a,L);L("release.name");a.b.extend(b"pz-authenticated-release\0");L("null");a.b.extend(b"\0");L("public");a.b.extend(PUB)
    L("expected");a.b.extend(body);L("sha");a.b.extend(sha_native())
    return dynamic_elf(bytearray(a.finish()),ext)
if __name__=="__main__":
    p=Path(sys.argv[1]);b=layout();p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
