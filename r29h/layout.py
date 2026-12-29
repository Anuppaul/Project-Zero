"""External literal-byte extension: continuity-preserving keyring update."""
import hashlib
import struct
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
PIN="39785766f382a071613fe0bcc6b90b944a344788b640c664948e8abf268f2843"
START,LIMIT=0x400,0x1000
BAD,AUTH,TARGET,UPDATE=0x5cf5,0x55df,0x5901,0x3479
MODE,EXISTS,REC=8,36,44
OLD,KRNEW=1792,2768
SLOT=KRNEW+48

def u(n):return struct.pack("<I",n)

def derive(parent):
    if hashlib.sha256(parent).hexdigest()!=PIN:raise ValueError("parent pin")
    b=bytearray(parent)
    if any(b[START:LIMIT]):raise ValueError("nonempty RX padding")
    code=bytearray();labels={};fixes=[]
    def h(s):code.extend(bytes.fromhex(s))
    def L(name):
        if name in labels:raise ValueError("duplicate label")
        labels[name]=START+len(code)
    def rel(op,dest):
        h(op);fixes.append((len(code),dest));code.extend(bytes(4))
    def j(dest):rel("e9",dest)
    def z(dest):rel("0f84",dest)
    def nz(dest):rel("0f85",dest)
    def cmpv(off,n):h("41837c24"+f"{off:02x}{n:02x}")
    def setv(off,n):h("41c74424"+f"{off:02x}");code.extend(u(n))
    def mov(op,off):h(op);code.extend(u(off))
    # Last inherited selector miss; exact NUL-terminated keyring-update-safe.
    L("selector");h("498b7710");rel("488d3d","name");h("b914000000 f3a6");nz(BAD)
    setv(MODE,15);j(0x1224)
    L("dispatch");cmpv(MODE,15);z(UPDATE)
    h("4181bc240800000008000000");j(0x1c4e)
    # Existing root-signed composite, monotonic ring and anchor sequence
    # checks have completed. This is before any pending cleanup or writes.
    L("guard");cmpv(MODE,15);nz("commit")
    cmpv(EXISTS,0);z("no_state")
    setv(REC,OLD);rel("e8",AUTH)
    # Candidate must retain the existing signer in ACTIVE status. The
    # inherited monotonic check independently ensures the public key
    # for this existing id is unchanged, even if its slot moves.
    mov("498b8424",OLD+16)
    for i in range(4):
        off=SLOT+48*i
        mov("493b8424",off);nz("next"+str(i))
        mov("4983bc24",off+8);h("01");nz(BAD);j("state_ok")
        L("next"+str(i))
    j(BAD)
    L("state_ok")
    mov("498b8424",OLD+24);h("4885c0");z("commit")
    setv(REC,OLD);rel("e8",TARGET);j("commit")
    L("no_state")
    # Do not permit a safe empty-state update to leave no active signer.
    for i in range(4):
        mov("4983bc24",SLOT+48*i+8);h("01");z("commit")
    j(BAD)
    L("commit")
    # Restore displaced edi load and enter the frozen commit path.
    h("418bbc2404000000");j(0x3581)
    L("name");code.extend(b"keyring-update-safe\0")
    for at,dest in fixes:
        t=labels[dest] if isinstance(dest,str) else dest
        struct.pack_into("<i",code,at,t-(START+at+4))
    if START+len(code)>LIMIT:raise ValueError("RX padding exhausted")
    def branch(at,old,dest,op):
        if b[at:at+len(old)]!=old:raise ValueError("patch site")
        o=bytes.fromhex(op);patch=o+struct.pack("<i",dest-at-len(o)-4)
        b[at:at+len(old)]=patch+b"\x90"*(len(old)-len(patch))
    branch(0x312,bytes.fromhex("0f85dd590000"),labels["selector"],"0f85")
    branch(0x332,bytes.fromhex("4181bc240800000008000000"),labels["dispatch"],"e9")
    branch(0x3579,bytes.fromhex("418bbc2404000000"),labels["guard"],"e9")
    b[START:START+len(code)]=code
    return bytes(b)

if __name__=="__main__":
    p=Path(sys.argv[1])
    data=derive((ROOT/"r29g/dbes-transition-rekey").read_bytes())
    p.write_bytes(data);p.chmod(0o755)
    p.with_suffix(".hex").write_text(data.hex(" ")+"\n")
    print(len(data),hashlib.sha256(data).hexdigest())
