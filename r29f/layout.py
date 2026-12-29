"""Direct literal-byte recovery extension of frozen R29-E (external layout)."""
import hashlib
import struct
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
PIN="b2d5c914af9a14a0c5b540bad52d21ff736b6f07b72e22557c79cfedf37b84cc"
START,LIMIT=0x10d3c,0x11000
BAD,AUTH,TARGET,EMIT=0x5cf5,0x55df,0x5901,0x5ca8
ANCHOR,PENDING=0xe995,0xe9a8
# Same frozen R29-D stack layout.
MODE,EXISTS,REC,KEXISTS,ANFD,ANEXISTS,ANPEND,PARENT=8,36,44,56,64,68,72,4
OLD,AN,ANP,ASTAT,APST,ST,BUF=1792,3296,3504,1152,1296,144,12288
FD=16
N=192

def u(n):return struct.pack("<I",n)

def derive(parent):
    if hashlib.sha256(parent).hexdigest()!=PIN:raise ValueError("parent pin")
    b=bytearray(parent)
    if any(b[START:LIMIT]):raise ValueError("padding")
    code=bytearray();labels={};fixes=[]
    def h(s):code.extend(bytes.fromhex(s))
    def L(name):
        if name in labels:raise ValueError(name)
        labels[name]=START+len(code)
    def rel(op,dest):
        h(op);fixes.append((len(code),dest,4));code.extend(bytes(4))
    def short(op,dest):
        h(op);fixes.append((len(code),dest,1));code.append(0)
    def j(dest):rel("e9",dest)
    def z(dest):rel("0f84",dest)
    def nz(dest):rel("0f85",dest)
    def cmpv(off,n):h("41837c24"+f"{off:02x}{n:02x}")
    def setv(off,n):h("41c74424"+f"{off:02x}");code.extend(u(n))
    def lea(op,off):h(op);code.extend(u(off))
    def sysc(n):
        if n<128:h("6a"+f"{n:02x}"+"58")
        else:h("b8");code.extend(u(n))
        h("0f05")
    def zero():h("4885c0");nz(BAD)
    def neg():h("4885c0");rel("0f88",BAD)
    def edi(off):h("418b7c24"+f"{off:02x}")
    def sync(off):edi(off);sysc(74);zero()
    def lookup(name):
        edi(ANFD);rel("488d35",name);lea("498d9424",ST);h("41ba00010000");sysc(262)
    # Inherited snapshot selector miss only.
    L("selector");h("498b7710");rel("488d3d","name");h("b90f000000 f3a6");nz(BAD)
    setv(MODE,13);j(0x1224)
    L("dispatch");cmpv(MODE,13);short("74","recover")
    h("4181bc240800000008000000");j(0x1c4e)
    L("recover");cmpv(KEXISTS,1);nz(BAD)
    # Authenticate state and active target under the inherited pair of locks.
    cmpv(EXISTS,0);short("74","request")
    setv(REC,OLD);rel("e8",AUTH)
    lea("498b8424",OLD+24);h("4885c0");short("74","request")
    setv(REC,OLD);rel("e8",TARGET)
    # Exact 192 bytes and EOF, with EINTR and short reads accounted for.
    L("request");lea("498db424",BUF);h("ba c1000000")
    L("read");h("31ff31c00f05 4883f8fc");short("74","read")
    neg();short("74","eof")
    h("4801c6 29c2");z(BAD);short("eb","read")
    L("eof");h("83fa01");nz(BAD)
    # Select effective anchor, or idempotent already-committed (no pending).
    cmpv(ANPEND,0);short("75","pending")
    lookup(PENDING);h("4883f8fe");nz(BAD)
    lea("4d8dac24",ASTAT);rel("4c8d35",ANCHOR);lea("498db424",AN);short("eb","compare")
    L("pending");lea("4d8dac24",APST);rel("4c8d35",PENDING);lea("498db424",ANP)
    L("compare");lea("498dbc24",BUF);h("b9c0000000 f3a6");nz(BAD)
    # Open selected file, compare saved stat (dev/inode/link/mode/uid/size),
    # and reread exact content before fsync, all while both leases held.
    edi(ANFD);h("4c89f6 ba00080a00 4531d2");sysc(257);neg();h("4189442410")
    edi(FD);lea("498db424",ST);sysc(5);zero()
    rel("e8","statcmp")
    edi(FD);lea("498db424",BUF+256);h("bac1000000 4531d2");sysc(17)
    h("483dc0000000");nz(BAD)
    lea("498dbc24",BUF);lea("498db424",BUF+256);h("b9c0000000 f3a6");nz(BAD)
    sync(FD);sync(PARENT)
    cmpv(ANPEND,0);short("74","after")
    # Publish validated pending anchor. No replacement if committed absent.
    edi(ANFD);rel("488d35",PENDING);h("89fa");rel("4c8d15",ANCHOR);h("4531c0")
    cmpv(ANEXISTS,0);short("75","rename");h("41b801000000")
    L("rename");sysc(316);zero()
    L("after");lookup(ANCHOR);zero()
    rel("e8","statcmp")
    lookup(PENDING);h("4883f8fe");nz(BAD)
    sync(ANFD)
    lea("498db424",BUF);h("bac0000000 6a015f");j(EMIT)
    L("statcmp");h("4c89ee");lea("498dbc24",ST);h("6a3859 f3a6");nz(BAD);h("c3")
    L("name");code.extend(b"recover-anchor\0")
    for at,dest,width in fixes:
        t=labels[dest] if isinstance(dest,str) else dest
        struct.pack_into("<b" if width==1 else "<i",code,at,t-(START+at+width))
    if START+len(code)>LIMIT:raise ValueError(f"extension {len(code)} exceeds {LIMIT-START} bytes")
    def branch(at,old,dest,prefix):
        if b[at:at+len(old)]!=old:raise ValueError("patch site")
        op=bytes.fromhex(prefix);patch=op+struct.pack("<i",dest-at-len(op)-4)
        b[at:at+len(old)]=patch+b"\x90"*(len(old)-len(patch))
    branch(0x10b9f,bytes.fromhex("0f855051ffff"),labels["selector"],"0f85")
    branch(0x10bc8,bytes.fromhex("4181bc240800000008000000"),labels["dispatch"],"e9")
    b[START:START+len(code)]=code
    ph=64+2*56
    if struct.unpack_from("<IIQQQQQQ",b,ph)!=(1,5,0,0x400000,0x400000,START,START,4096):
        raise ValueError("RX header")
    struct.pack_into("<QQ",b,ph+32,START+len(code),START+len(code))
    return bytes(b)

if __name__=="__main__":
    p=Path(sys.argv[1])
    data=derive((ROOT/"r29e/dbes-transition-snapshot").read_bytes())
    p.write_bytes(data);p.chmod(0o755)
    p.with_suffix(".hex").write_text(data.hex(" ")+"\n")
    print(len(data),hashlib.sha256(data).hexdigest())
