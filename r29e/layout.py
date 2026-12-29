"""External direct-byte extension of the frozen R29-D executable.
Only literal instructions, relative displacement packing and ELF size fields.
"""
import hashlib
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PIN = "7e309f7118d722865ace6f90423417b4781462209ec806ba851554ec7f067af4"
START = 0x10b8d
LIMIT = 0x11000
BAD = 0x5cf5
AUTH = 0x55df
TARGET = 0x5901
EMIT = 0x5ca8
MODE, EXISTS, REC, KEXISTS, ANPEND = 8, 36, 44, 56, 72
OLD, KR, AN, ANP, BUF = 1792, 2448, 3296, 3504, 12288
N = 736

def u32(n):
    return struct.pack("<I", n)

def derive(parent):
    if hashlib.sha256(parent).hexdigest() != PIN:
        raise ValueError("frozen parent identity")
    b = bytearray(parent)
    if any(b[START:LIMIT]):
        raise ValueError("reserved RX padding is not zero")
    code = bytearray()
    labels = {}
    fixes = []
    def h(s):
        code.extend(bytes.fromhex(s))
    def label(n):
        if n in labels:
            raise ValueError(n)
        labels[n] = START + len(code)
    def rel(op, dest):
        h(op)
        fixes.append((len(code), dest))
        code.extend(bytes(4))
    def setv(off, value):
        h("41c78424"); code.extend(u32(off) + u32(value))
    def cmpv(off, value):
        h("4181bc24"); code.extend(u32(off) + u32(value))
    def lea(op, off):
        h(op); code.extend(u32(off))
    def copy(src, dst, size):
        lea("498db424", src); lea("498dbc24", dst)
        h("b9"); code.extend(u32(size)); h("f3a4")
    def flag(mask):
        h("41818c24"); code.extend(u32(BUF+16) + u32(mask))
    # Unknown-command path: add exact NUL-terminated selector.
    label("selector")
    h("498b7710"); rel("488d3d", "name"); h("b909000000 f3a6")
    rel("0f85", BAD); setv(MODE, 12); rel("e9", 0x1224)
    # All inherited commands replay original comparison, including its flags.
    label("dispatch")
    cmpv(MODE, 12); rel("0f84", "snapshot")
    cmpv(MODE, 8); rel("e9", 0x1c4e)
    # Both inherited private locks and anchor validation already succeeded.
    # Authenticate state and verify active target as status does.
    label("snapshot")
    cmpv(EXISTS, 0); rel("0f84", "verified")
    setv(REC, OLD); rel("e8", AUTH)
    lea("498b8424", OLD+24); h("4885c0"); rel("0f84", "verified")
    setv(REC, OLD); rel("e8", TARGET)
    label("verified")
    # Zero entire report after target() uses BUF as scratch.
    lea("498dbc24", BUF); h("31c0 b9"); code.extend(u32(N//8)); h("fc f348ab")
    setv(BUF, int.from_bytes(b"PZDB", "little"))
    setv(BUF+4, int.from_bytes(b"SN01", "little"))
    setv(BUF+8, 1); setv(BUF+12, N)
    cmpv(KEXISTS, 0); rel("0f84", "output")
    flag(1); copy(KR, BUF+24, 304)
    cmpv(EXISTS, 0); rel("0f84", "anchor")
    flag(2); copy(OLD, BUF+328, 216)
    label("anchor")
    cmpv(ANPEND, 0); rel("0f85", "pending")
    copy(AN, BUF+544, 192); rel("e9", "output")
    label("pending")
    flag(4); copy(ANP, BUF+544, 192)
    label("output")
    lea("498db424", BUF); h("bae0020000 bf01000000"); rel("e9", EMIT)
    label("name"); code.extend(b"snapshot\0")
    for at, dest in fixes:
        target = labels[dest] if isinstance(dest, str) else dest
        struct.pack_into("<i", code, at, target - (START + at + 4))
    if START + len(code) > LIMIT:
        raise ValueError("extension outside RX padding")
    def branch(at, old, target):
        if b[at:at+len(old)] != old:
            raise ValueError("unexpected patch site")
        patch = b"\xe9" + struct.pack("<i", target - at - 5)
        b[at:at+len(old)] = patch + b"\x90"*(len(old)-len(patch))
    branch(0x121f, bytes.fromhex("e9d14a0000"), labels["selector"])
    branch(0x1c42, bytes.fromhex("4181bc240800000008000000"), labels["dispatch"])
    b[START:START+len(code)] = code
    # PHDR index 2: enlarge only RX p_filesz and p_memsz into existing zero padding.
    ph = 64 + 2*56
    if struct.unpack_from("<IIQQQQQQ", b, ph) != (1,5,0,0x400000,0x400000,START,START,4096):
        raise ValueError("unexpected RX program header")
    struct.pack_into("<QQ", b, ph+32, START+len(code), START+len(code))
    return bytes(b)

if __name__ == "__main__":
    dest = Path(sys.argv[1])
    data = derive((ROOT/"r29d/dbes-transition-keyring").read_bytes())
    dest.write_bytes(data)
    dest.chmod(0o755)
    dest.with_suffix(".hex").write_text(data.hex(" ")+"\n")
    print(len(data), hashlib.sha256(data).hexdigest())
