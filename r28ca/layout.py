"""Literal x86-64 resource guard; only byte packing and relative fixups."""
import hashlib
from pathlib import Path
import struct
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm,elf
PIN="972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749"
NORMAL=(2,4194304,0,512,67108864) # CPU, FSIZE, CORE, NOFILE, AS
# Fixed lab profiles. No caller-supplied resource values, path or argv.
PROFILES={
 "build-v2":("author-build-v2",NORMAL),
 "inspect":("author-inspect",NORMAL),
 "authority-snapshot":("author-authority-snapshot",NORMAL),
 "lab-as2m":("author-build-v2",(2,4194304,0,512,2097152)),
 "lab-fsize512k":("author-build-v2",(2,524288,0,512,67108864)),
 "lab-nofile128":("author-build-v2",(2,4194304,0,128,67108864)),
}
def layout():
    payload=(ROOT/"r28l/dbes-control-run").read_bytes()
    assert len(payload)==25357 and hashlib.sha256(payload).hexdigest()==PIN
    a=Image();h,L,j=a.h,a.label,a.rel
    def sc(n):h("b8"+imm(n)+" 0f05")
    def nz(l):j("0f85",l)
    def z(l):j("0f84",l)
    def jb(l):j("0f82",l)
    def neg(l):h("4885c0");j("0f88",l)
    def zero(l):h("4885c0");nz(l)
    def go(l):j("e9",l)
    # r15 original argv; r12 private stack workspace; r13 immutable profile;
    # r14 exact dispatcher selector; rbx owned memfd.
    h("4989e7 4881ec00900000 4989e4 fc")
    h("49833f02");nz("bad.args")
    for i,(name,(cmd,_)) in enumerate(PROFILES.items()):
        h("498b7710");j("488d3d","arg."+str(i));h("b9"+imm(len(name)+1)+" f3a6")
        nz("next."+str(i));j("4c8d2d","profile."+str(i));j("4c8d35","cmd."+str(i));go("authority")
        L("next."+str(i))
    go("bad.args")
    L("authority")
    # Reject closed standard and authority FDs. Drop all unrelated FDs.
    for fd in range(6):
        h("bf"+imm(fd)+" be01000000 31d2");sc(72);neg("bad.fd")
    h("bf06000000 beffffffff 31d2");sc(436);zero("bad.fd")
    # prlimit64(self, resource, NULL, &old); never raise either existing
    # soft or hard ceiling, even if a privileged caller could do so.
    for i,resource in enumerate((0,1,4,7,9)):
        off=16*i
        h("31ff be"+imm(resource)+" 31d2 4d89e2");sc(302);zero("bad.limit")
        h("498b0424 493b85"+imm(off));jb("bad.inherited")
        h("498b442408 493b85"+imm(off+8));jb("bad.inherited")
        h("31ff be"+imm(resource)+" 498d95"+imm(off)+" 4531d2");sc(302);zero("bad.limit")
        h("31ff be"+imm(resource)+" 31d2 4d89e2");sc(302);zero("bad.limit")
        h("498b0424 493b85"+imm(off));nz("bad.limit")
        h("498b442408 493b85"+imm(off+8));nz("bad.limit")
    # Reduce mode: no privilege gain on any descendant exec.
    h("bf26000000 be01000000 31d2 4531d2 4531c0");sc(157);zero("bad.limit")
    # Embed the exact already-reviewed executable, no caller supplied bytes.
    j("488d3d","memname");h("be13000000");sc(319);neg("bad.image");h("89c3")
    j("4c8d0d","payload");h("41b8"+imm(len(payload)))
    L("write")
    h("89df 4c89ce 4489c2");sc(1)
    h("4883f8fc");z("write");h("4885c0");j("0f8e","bad.image")
    h("4901c1 4929c0");nz("write")
    h("89df be40010000");sc(91);zero("bad.image")
    h("89df be09040000 ba3f000000");sc(72);zero("bad.image")
    h("89df be0a040000 31d2");sc(72);h("83f83f");nz("bad.image")
    # Sealed byte-for-byte reread and independent EOF check.
    L("pread")
    h("89df 498db42400010000 ba"+imm(len(payload))+" 4531d2");sc(17)
    h("4883f8fc");z("pread");h("3d"+imm(len(payload)));nz("bad.image")
    j("488d35","payload");h("498dbc2400010000 b9"+imm(len(payload))+" f3a6");nz("bad.image")
    h("89df 498db42400010000 ba01000000 41ba"+imm(len(payload)));sc(17);zero("bad.image")
    # Exact argv and empty environment. No shell, external runtime, user path
    # or arbitrary executable. Successful exec replaces guard; stdout is
    # reserved entirely for the downstream binary protocol.
    j("488d05","argv0");h("4989442420 4d89742428 49c744243000000000 49c744243800000000")
    h("89df");j("488d35","empty");h("498d542420 4d8d542438 41b800100000");sc(322);go("bad.exec")
    for label,code in (("bad.args",64),("bad.fd",65),("bad.inherited",66),("bad.limit",67),("bad.image",68),("bad.exec",69)):
        L(label);h("bf"+imm(code));sc(60);h("0f0b")
    L("memname");a.b.extend(b"pz-resource-guard-dispatch\0")
    L("argv0");a.b.extend(b"dbes-control-run\0")
    L("empty");a.b.extend(b"\0")
    for i,(name,(cmd,values)) in enumerate(PROFILES.items()):
        L("arg."+str(i));a.b.extend(name.encode()+b"\0")
        L("cmd."+str(i));a.b.extend(cmd.encode()+b"\0")
        L("profile."+str(i))
        for v in values:a.b.extend(struct.pack("<QQ",v,v))
    L("payload");a.b.extend(payload)
    return elf(a.finish())
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    data=layout();p=out/"dbes-resource-guard";p.write_bytes(data);p.chmod(0o755)
    (out/"dbes-resource-guard.hex").write_text(data.hex(" ")+"\n")
    print(len(data),hashlib.sha256(data).hexdigest())
