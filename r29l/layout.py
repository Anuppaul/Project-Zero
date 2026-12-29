"""External literal byte layout for unified release and recovery."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
COMPONENTS=(
 ("bootstrap","r29j/dbes-transition-bootstrap",74589,"4219179f9a6a57db23a7e5fe9af8f35240c86fb0db268f33f22f353979239571"),
 ("rc1","r28b/dbes-deploy",76724,"fbd346aca789cf0e9a7cac04d08d81b01495ad290fe8e1d8043ad0ba49277d48"),
 ("rc2","r28e/dbes-deploy-rc2",78400,"6ff43c5f8f6acadfd893057d9fec659d5f760480eb7047178ae6900eec5f7698"),
 ("archive1","r28a/dist/project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64.tar.gz",119996,"b177b1d65740dc0484c9ea20365aef4bc59a250efc82c23636d6779f176e414f"),
 ("archive2","r28e/dist/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz",112853,"1362c6ee85e27506fa15da373470dffd3a466d175774afddea5bd4476a26eb64"),
 ("recover1","r29l/dbes-recovery-rc1",37320,"219b55606ea8cb6bd01d891a47cece08311e133c79f37dddf29d0a4ccf6b8180"),
 ("recover2","r29l/dbes-recovery-rc2",38147,"d46d028870451e2857baa56de8f7b31bd9634daf794a3134e906b2d0359cd84e"),
)
def layout():
    data={}
    for name,path,n,pin in COMPONENTS:
        b=(ROOT/path).read_bytes()
        assert (n is None or len(b)==n) and hashlib.sha256(b).hexdigest()==pin
        data[name]=b
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l)
    go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def zero(l="io"):h("4885c0");nz(l)
    def put(o,v):h("41c78424"+imm(o)+imm(v))
    def load(o):h("418b8424"+imm(o))
    def loadq(o):h("498b8424"+imm(o))
    def store(o):h("41898424"+imm(o))
    def storeq(o):h("49898424"+imm(o))
    def edi(o):h("418bbc24"+imm(o))
    def edx(o):h("418b9424"+imm(o))
    def addr(reg,o):h({"rdi":"498dbc24","rsi":"498db424","rdx":"498d9424"}[reg]+imm(o))
    def ptr(o,l):j("488d05",l);storeq(o)
    def argmatch(off,n,l):
        h("498bb7"+imm(off));j("488d3d","str."+n);h("b9"+imm(len(n)+1)+" f3a6");z(l)
    EP,EN,AP,AN,FIRST,EXEFD,ARCFD,NEED,ARGV,ENV=0,8,16,24,32,36,40,44,48,56
    h("4989e7 4883ec40 4989e4 fc");put(NEED,0);put(FIRST,4)
    h("31c0");storeq(ENV);h("498d4710");storeq(ARGV)
    h("49833f03");z("select");h("49833f04");nz("usage")
    L("select");argmatch(16,"bootstrap","boot");argmatch(16,"rc1","rc1");argmatch(16,"rc2","rc2");go("usage")
    L("boot");ptr(EP,"blob.bootstrap");put(EN,len(data["bootstrap"]))
    for n in ("install","verify","resync","recover-stage","quarantine-stage","launch"):argmatch(24,n,"boot."+n)
    go("usage")
    for n in ("install","verify","resync","recover-stage","quarantine-stage","launch"):
        L("boot."+n);h("49833f"+("03" if n in ("install","verify") else "04"));nz("usage")
        if n=="launch":put(FIRST,6)
        go("admit")
    for name,i in (("rc1",1),("rc2",2)):
        L(name);h("49833f03");nz("usage")
        ptr(EP,"blob."+name);put(EN,len(data[name]))
        ptr(AP,"blob.archive"+str(i));put(AN,len(data["archive"+str(i)]))
        for n in ("stage","admit"):argmatch(24,n,"with.archive")
        for n in ("publish","inspect"):argmatch(24,n,"admit")
        for n in ("inventory","retain","restore","sync-published","sync-retained"):argmatch(24,n,"recover."+name)
        go("usage")
        L("recover."+name);ptr(EP,"blob.recover"+str(i));put(EN,len(data["recover"+str(i)]));go("admit")
    L("with.archive");put(NEED,1)
    # Require all ABI descriptors before allocating anything; no accidental
    # replacement of missing authority by a memfd. Close all unrelated FDs.
    L("admit");h("4531ed")
    L("fd.loop");h("4489ef be01000000 31d2");sc(72);h("4885c0");neg("usage")
    h("41ffc5");load(FIRST);h("4139c5");nz("fd.loop")
    # All authority FDs must be ordinary open descriptors, not O_PATH.
    h("41bd03000000")
    L("authority.loop");h("4489ef be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")
    h("41ffc5");load(FIRST);h("4139c5");nz("authority.loop")
    edi(FIRST);h("beffffffff 31d2");sc(436);zero()
    j("488d3d","exec.name");h("be13000000");sc(319)
    h("413b8424"+imm(FIRST));nz("io");store(EXEFD)
    edi(EXEFD);loadq(EP);h("4889c6");edx(EN);call("write")
    edi(EXEFD);h("be40010000");sc(91);zero()
    edi(EXEFD);h("be09040000 ba3f000000");sc(72);zero()
    edi(EXEFD);h("be0a040000 31d2");sc(72);h("83f83f");nz("io")
    load(NEED);h("85c0");z("exec")
    # Archive descriptor is sealed non-executable, rewind, and substitute
    # stdin. Caller-provided input never controls archive bytes.
    j("488d3d","arc.name");h("be0b000000");sc(319);h("4885c0");neg("io");store(ARCFD)
    edi(ARCFD);loadq(AP);h("4889c6");edx(AN);call("write")
    edi(ARCFD);h("be09040000 ba0f000000");sc(72);zero()
    edi(ARCFD);h("be0a040000 31d2");sc(72);h("83f82f");nz("io")
    edi(ARCFD);h("31f6 31d2");sc(8);zero()
    edi(ARCFD);h("31f6 31d2");sc(292);zero()
    edi(ARCFD);sc(3);zero()
    L("exec");edi(EXEFD);j("488d35","null");loadq(ARGV);h("4889c2")
    h("4d8d9424"+imm(ENV)+" 41b800100000");sc(322);go("io")
    L("write");h("4189f8 4989f1 4189d5")
    L("write.loop");h("4585ed");z("write.done");h("4489c7 4c89ce 4489ea");sc(1)
    h("4883f8fc");z("write.loop");h("4885c0");j("0f8e","io");h("4901c1 4129c5");go("write.loop")
    L("write.done");h("c3")
    L("usage");h("bf01000000");go("exit")
    L("io");h("bf04000000")
    L("exit");sc(60);h("0f0b")
    for n in ("bootstrap","rc1","rc2","install","verify","resync","recover-stage","quarantine-stage","launch","stage","admit","publish","inspect","inventory","retain","restore","sync-published","sync-retained"):
        L("str."+n);a.b.extend(n.encode()+b"\0")
    for n,v in (("exec.name","pz-release-exec"),("arc.name","pz-release-archive"),("null","")):
        L(n);a.b.extend(v.encode()+b"\0")
    start=len(a.b)
    for n in data:L("blob."+n);a.b.extend(data[n])
    image=elf(a.finish())
    return image, start+176
if __name__=="__main__":
    p=Path(sys.argv[1]);b,n=layout();p.write_bytes(b);p.chmod(0o755)
    p.with_suffix(".dispatcher.hex").write_text(b[:n].hex(" ")+"\n")
    print(len(b),n,hashlib.sha256(b).hexdigest())
