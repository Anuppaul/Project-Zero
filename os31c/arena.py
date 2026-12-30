"""Managed arena API, literal amd64 bytes; Python only packs branch displacements."""
from pathlib import Path
from struct import pack_into

class Image:
    def __init__(self):
        self.b=bytearray()
        self.labels={}
        self.fixes=[]
    def h(self,s):
        self.b.extend(bytes.fromhex(s))
    def label(self,n):
        assert n not in self.labels
        self.labels[n]=len(self.b)
    def rel(self,op,label):
        self.h(op)
        self.fixes.append((len(self.b),label))
        self.h("00000000")
    def finish(self):
        for off,dst in self.fixes:
            pack_into("<i",self.b,off,self.labels[dst]-off-4)
        return bytes(self.b)

def body():
    a=Image()
    h,L,j=a.h,a.label,a.rel
    L("map")
    h("41ba00000000")
    j("e9","common")
    L("protect")
    h("41ba01000000")
    j("e9","common")
    L("unmap")
    h("41ba02000000")
    # R10D operation. Validate common extents before any table access.
    L("common")
    h("4885ff");j("0f84","bad")
    h("4885f6");j("0f84","bad")
    h("4881fa00020000");j("0f83","bad")
    h("48f7c607000000");j("0f85","bad")
    h("488d8700001000 4839f8");j("0f82","bad")
    h("4c8d8600100000 4939f0");j("0f82","bad")
    # Non-overlap of the exact caller-owned state and table spans.
    h("4839c6");j("0f83","separate")
    h("4c39c7");j("0f82","bad")
    L("separate")
    h("4c8d0cd6")
    h("4585d2");j("0f85","mapped_input")
    # Map: PA nonzero, aligned, fits the managed 4 GiB physical window.
    h("4885c9");j("0f84","bad")
    h("48f7c1ff0f0000");j("0f85","bad")
    h("4889c8 48c1e820 4885c0");j("0f85","bad")
    h("4989cb 4d89d8 49c1e80c 4901f8")
    h("41803802");j("0f85","bad")
    h("49833900");j("0f85","bad")
    j("e9","alias_scan")

    L("mapped_input")
    # Validate operation-specific argument first.
    h("4183fa02");j("0f84","unmap_arg")
    h("4883f902");j("0f87","bad")
    j("e9","read_mapped")
    L("unmap_arg")
    h("4885c9");j("0f85","bad")
    L("read_mapped")
    # Restrict leaf PTE to managed aligned PA and exact supported modes with A/D.
    h("498b01 4189c3 4181e300f0ffff 4585db");j("0f84","bad")
    h("4989c0 4d31d8 4983e09f")
    h("4983f801");j("0f84","mapped_mode_ok")
    h("48b80100000000000080 4939c0");j("0f84","mapped_mode_ok")
    h("4883c002 4939c0");j("0f85","bad")
    L("mapped_mode_ok")
    h("4d89d8 49c1e80c 4901f8 41803803");j("0f85","bad")

    # Reject stale/duplicate physical address anywhere else in the table.
    # Inspect the managed PA field even in a malformed/non-present sibling.
    L("alias_scan")
    h("4889f7 488d9600100000")
    L("alias_next")
    h("4c39cf");j("0f84","alias_advance")
    h("8b07 2500f0ffff 4439d8");j("0f84","bad")
    L("alias_advance")
    h("4883c708 4839d7");j("0f85","alias_next")
    # No possible semantic failure past this point. The trusted caller owns
    # single-core mutation and targeted INVLPG after success.
    h("4585d2");j("0f84","commit_map")
    h("4183fa02");j("0f84","commit_unmap")
    # Protect: preserve hardware Accessed/Dirty, never set writable+executable.
    h("498b01 83e060 4c09d8 4883c801")
    h("83f902");j("0f84","publish")
    h("480fbae83f 85c9");j("0f84","publish")
    h("4883c802")
    L("publish")
    h("498901")
    j("e9","ok")
    L("commit_map")
    h("4c89d8 480fbae83f 4883c803 41c60003 498901")
    j("e9","ok")
    L("commit_unmap")
    h("49c70100000000 41c60002")
    L("ok")
    h("31c0c3")
    L("bad")
    h("48c7c0eaffffffc3")
    return a.finish(), {name:a.labels[name] for name in ("map","protect","unmap")}

if __name__=="__main__":
    import sys
    dest=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name("arena.bin"))
    b,labels=body()
    dest.write_bytes(b)
    print(len(b),"bytes",labels)
