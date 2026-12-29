"""External literal-byte extension: rekey the state without release transition."""
import hashlib
import struct
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
PIN="bb326b84447dc0bd3facbcc78f5e1b0ab7db989b94a7d33f1527c9ddea0d69d4"
START,LIMIT=0x300,0x1000
BAD,AUTH,TARGET,PRECOMMIT,MUTATION=0x5cf5,0x55df,0x5901,0x2018,0x1d71
MODE,EXISTS,REC,KEXISTS=8,36,44,56
OLD,NEW=1792,2016

def u(n):return struct.pack("<I",n)

def derive(parent):
    if hashlib.sha256(parent).hexdigest()!=PIN:raise ValueError("parent pin")
    b=bytearray(parent)
    # The parent RX LOAD includes this unused first-page span. The dynamic
    # symbols, strings, hash and RELA table all end strictly before it.
    if any(b[START:LIMIT]):raise ValueError("nonempty RX padding")
    code=bytearray();labels={};fixes=[]
    def h(s):code.extend(bytes.fromhex(s))
    def L(name):labels[name]=START+len(code)
    def rel(op,dest):
        h(op);fixes.append((len(code),dest));code.extend(bytes(4))
    def j(dest):rel("e9",dest)
    def z(dest):rel("0f84",dest)
    def nz(dest):rel("0f85",dest)
    def cmpv(off,n):h("41837c24"+f"{off:02x}{n:02x}")
    def setv(off,n):h("41c74424"+f"{off:02x}");code.extend(u(n))
    def mov(op,off):h(op);code.extend(u(off))
    # Exact new selector reached only after every inherited selector misses.
    L("selector");h("498b7710");rel("488d3d","name");h("b90c000000 f3a6");nz(BAD)
    setv(MODE,14);j(0x1224)
    # Existing dispatch: preserve comparison flags for all original modes.
    L("dispatch");cmpv(MODE,14);z("admit")
    h("4181bc240800000008000000");j(0x1c4e)
    L("admit")
    cmpv(KEXISTS,1);nz(BAD)
    cmpv(EXISTS,1);nz(BAD)
    setv(REC,OLD);rel("e8",AUTH)
    # Inherited mutation reads exact 408-byte state+anchor, authenticates
    # both, binds anchor and verifies increasing sequence and state generation.
    j(MUTATION)
    L("transition");cmpv(MODE,14);z("rekey")
    h("4181bc240800000001000000");j(0x1e92)
    L("rekey")
    # Only signing key identifier may change in the state body apart from generation.
    mov("498b8424",OLD+16);mov("493b8424",NEW+16);z(BAD)
    mov("498db424",OLD+24);mov("498dbc24",NEW+24)
    h("b980000000 f3a6");nz(BAD)
    # Exact installed active tree is mandatory if a current profile exists.
    mov("498b8424",NEW+24);h("4885c0");z("commit")
    setv(REC,NEW);rel("e8",TARGET)
    L("commit");j(PRECOMMIT)
    L("name");code.extend(b"rekey-state\0")
    for at,dest in fixes:
        t=labels[dest] if isinstance(dest,str) else dest
        struct.pack_into("<i",code,at,t-(START+at+4))
    if START+len(code)>LIMIT:raise ValueError("RX padding exhausted")
    def branch(at,old,dest,op):
        if b[at:at+len(old)]!=old:raise ValueError("patch site")
        o=bytes.fromhex(op);patch=o+struct.pack("<i",dest-at-len(o)-4)
        b[at:at+len(old)]=patch+b"\x90"*(len(old)-len(patch))
    branch(0x10d4e,bytes.fromhex("0f85a14fffff"),labels["selector"],"0f85")
    branch(0x10d6a,bytes.fromhex("4181bc240800000008000000"),labels["dispatch"],"e9")
    branch(0x1e86,bytes.fromhex("4181bc240800000001000000"),labels["transition"],"e9")
    b[START:START+len(code)]=code
    # No ELF headers, dynamic data, file size or native dependency changes.
    return bytes(b)

if __name__=="__main__":
    p=Path(sys.argv[1])
    data=derive((ROOT/"r29f/dbes-transition-recovery").read_bytes())
    p.write_bytes(data);p.chmod(0o755)
    p.with_suffix(".hex").write_text(data.hex(" ")+"\n")
    print(len(data),hashlib.sha256(data).hexdigest())
