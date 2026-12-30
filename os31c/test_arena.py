"""Actual host RX x86-64 calls against independent arena-state oracle.

This tests only native record/PTE mutations; it never installs a process page
table, performs INVLPG, or claims actual guest translation or W^X faults.
"""
import ctypes as C
import hashlib
import mmap
import random
import statistics
import struct
import sys
import time
from pathlib import Path
from arena import body

U64=(1<<64)-1
FRAMES=1<<20
SLOTS=512
PA=0xfffff000
NX=1<<63
AD=0x60
MODE={0:NX|1,1:NX|3,2:1}
SZ=FRAMES
PTSZ=8*SLOTS
HERE=Path(__file__).resolve().parent
LIB=C.CDLL(None,use_errno=True)
LIB.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
LIB.mprotect.restype=C.c_int

def guarded(size):
    p=mmap.PAGESIZE
    assert size%p==0
    mm=mmap.mmap(-1,size+2*p,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    addr=C.addressof(C.c_char.from_buffer(mm))
    assert LIB.mprotect(addr,p,0)==0
    assert LIB.mprotect(addr+p+size,p,0)==0
    return mm,addr+p

class Oracle:
    def __init__(self):
        self.s=bytearray(SZ)
        self.pt=[0]*SLOTS
    def step(self,op,slot,arg):
        if slot>=SLOTS: return -22
        if op=="map":
            if arg==0 or arg>=2**32 or arg%4096: return -22
            pa=arg
            if self.s[pa//4096]!=2 or self.pt[slot]!=0:return -22
        elif op in ("protect","unmap"):
            if op=="protect" and arg not in MODE:return -22
            if op=="unmap" and arg!=0:return -22
            leaf=self.pt[slot]
            pa=leaf&PA
            permission=(leaf&~PA)&~AD
            if pa==0 or permission not in MODE.values() or self.s[pa//4096]!=3:return -22
        else:raise AssertionError(op)
        if any(i!=slot and q&PA==pa for i,q in enumerate(self.pt)):return -22
        if op=="map":
            self.s[pa//4096]=3
            self.pt[slot]=pa|MODE[1]
        elif op=="protect":
            self.pt[slot]=pa|MODE[arg]|(self.pt[slot]&AD)
        else:
            self.pt[slot]=0
            self.s[pa//4096]=2
        return 0

def main():
    data=(HERE/"arena.bin" if len(sys.argv)<2 else Path(sys.argv[1])).read_bytes()
    rebuilt,labels=body()
    assert data==rebuilt
    print("SHA256",hashlib.sha256(data).hexdigest(),len(data),"bytes",labels,flush=True)
    page=mmap.PAGESIZE
    code=mmap.mmap(-1,page,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    code.write(data)
    addr=C.addressof(C.c_char.from_buffer(code))
    assert LIB.mprotect(addr,page,mmap.PROT_READ|mmap.PROT_EXEC)==0
    native={name:C.CFUNCTYPE(C.c_int64,*([C.c_uint64]*4))(addr+off) for name,off in labels.items()}
    sm,s=guarded(SZ)
    tm,t=guarded(PTSZ)
    oracle=Oracle()
    def state(i,v):
        oracle.s[i]=v; C.memset(s+i,v,1)
    def pte(i,v):
        oracle.pt[i]=v; C.c_uint64.from_address(t+8*i).value=v
    def compare():
        assert C.string_at(s,SZ)==oracle.s, "allocator state mismatch"
        assert C.string_at(t,PTSZ)==struct.pack("<512Q",*oracle.pt), "PTE table mismatch"
    def reset():
        oracle.s[:]=bytes(SZ);oracle.pt[:]=[0]*SLOTS
        C.memset(s,0,SZ);C.memset(t,0,PTSZ)
    counts={op:[0,0] for op in native}
    def step(op,slot,arg,status=None):
        expected=oracle.step(op,slot,arg)
        if status is not None:assert expected==status,(op,slot,arg,expected,status)
        result=native[op](s,t,slot,arg)
        assert expected==result,(op,slot,arg,expected,result)
        counts[op][0 if result==0 else 1]+=1
        compare()

    # Exact extrema and all transition modes/AD combinations. Real hardware
    # Accessed/Dirty setting is emulated solely as an external input mutation.
    for slot,idx in [(0,1),(511,FRAMES-1),(256,0x80000)]:
        pa=idx*4096
        state(idx,2)
        step("map",slot,pa,0)
        step("map",slot,pa,-22)
        step("map",slot^1,pa,-22)
        for mode in (0,1,2):
            for ad in (0,0x20,0x40,AD):
                pte(slot,(oracle.pt[slot]&~AD)|ad)
                for new in (mode,1,2,0):
                    step("protect",slot,new,0)
                    assert oracle.pt[slot]==pa|MODE[new]|ad
        step("unmap",slot,0,0)
        assert oracle.s[idx]==2
        step("unmap",slot,0,-22)
        step("map",slot,pa,0)
        step("unmap",slot,0,0)
    # Explicit legal state transitions: reserved/free/already-mapped/invalid
    # frame cannot be mapped. Frame zero remains forbidden even if marked 2.
    for v in (0,1,3,4,255):
        state(7,v);step("map",0,7*4096,-22)
    state(0,2);step("map",0,0,-22);state(0,0)
    state(7,2);step("map",2,7*4096+1,-22)
    for bad in (0x100000000,2**63,U64,0x100001000):
        step("map",0,bad,-22)
    for bad in (512,513,2**32,U64):
        for op in native:step(op,bad,0,-22)
    for bad in (3,4,0x100000000,U64):
        step("protect",0,bad,-22);step("unmap",0,bad,-22)
    # Occupied nonpresent/malformed PTE cannot be overwritten.
    pte(1,0x20);step("map",1,7*4096,-22);pte(1,0)
    state(7,2)
    # Corrupt alias: even state2 must not be mapped if another slot contains
    # the same managed PA. Test present and nonpresent/malformed sibling.
    for alias in (7*4096,7*4096|MODE[1],7*4096|(1<<55)|0x04):
        pte(511,alias);step("map",0,7*4096,-22);pte(511,0)
    step("map",0,7*4096,0)
    for alias in (7*4096,7*4096|MODE[1],7*4096|(1<<55)|0x04):
        pte(511,alias)
        step("protect",0,2,-22);step("unmap",0,0,-22)
        pte(511,0)
    # Test all forbidden bits individually: all high PA bits, software/PAT/
    # global/cache/user bits, missing present, and writable executable.
    legal=7*4096|MODE[1]
    for bit in range(64):
        # Skip managed PA bits and mode/A/D bits, test those separately.
        if bit in (1,5,6,63) or 12<=bit<32:continue
        pte(0,legal^(1<<bit))
        step("protect",0,0,-22);step("unmap",0,0,-22)
    pte(0,7*4096|3)
    step("protect",0,0,-22);step("unmap",0,0,-22)
    pte(0,7*4096|NX)
    step("protect",0,0,-22);step("unmap",0,0,-22)
    pte(0,MODE[1])
    step("protect",0,0,-22);step("unmap",0,0,-22)
    pte(0,legal)
    for invalid in (0,1,2,4,255):
        state(7,invalid)
        step("protect",0,1,-22);step("unmap",0,0,-22)
    state(7,3)
    # invalid caller pointers that can be rejected *before* dereference:
    # null, wraparound, misaligned PT, overlap at each edge.
    malformed=[(0,t,0,0),(s,0,0,0),(U64-SZ+1,t,0,0),(s,U64-PTSZ+1,0,0),
               (s,t+1,0,0),(s,s,0,0),(s,s+SZ-8,0,0),(s,s-8,0,0),
               (t,t,0,0),(t-8,t,0,0),(t+8,t,0,0)]
    for args in malformed:
        for op,fn in native.items():
            assert fn(*args)==-22,(op,args)
            compare()
    step("unmap",0,0,0)
    reset()
    rng=random.Random(31003)
    # Seed a sparse physical-state distribution covering high and low indices.
    pool=rng.sample(range(1,FRAMES),2400)
    for i in pool:state(i,rng.choices([0,1,2],[1,2,9])[0])
    before={k:v.copy() for k,v in counts.items()}
    for _ in range(12000):
        op=rng.choices(["map","protect","unmap"],[5,3,2])[0]
        occupied=[i for i,q in enumerate(oracle.pt) if q!=0]
        slots=occupied if occupied and rng.randrange(4)!=0 and op!="map" else range(SLOTS)
        slot=rng.choice(slots)
        if rng.randrange(75)==0:slot=rng.choice([512,U64])
        if op=="map":
            arg=rng.choice(pool)*4096
            if rng.randrange(30)==0:arg=rng.choice([0,1,U64,2**32])
        elif op=="protect":
            arg=rng.choice([0,1,2,0,1,2,0,1,2,3,U64])
        else:
            arg=0 if rng.randrange(20) else 1
        # Hardware A/D flags on any current valid mapping; this is an input to
        # the host-safe policy test, not an actual page-table observation.
        if occupied and rng.randrange(4)==0:
            i=rng.choice(occupied);pte(i,oracle.pt[i]|rng.choice([0x20,0x40,AD]))
        step(op,slot,arg)
    delta={k:[v[0]-before[k][0],v[1]-before[k][1]] for k,v in counts.items()}
    active=[q&PA for q in oracle.pt if q]
    assert len(active)==len(set(active))
    assert set(q//4096 for q in active)=={i for i,x in enumerate(oracle.s) if x==3}
    assert all(q&~PA&~AD in MODE.values() for q in oracle.pt if q)
    print("PASS independent exact 12,000 seeded mutation states; [success,refusal]",delta,flush=True)
    print("PASS explicit edge cases + read/write/execute permission combinations + malformed PTE and alias/pointer refusals; total",counts,
          "extra malformed pointer calls",len(malformed)*len(native),flush=True)

    # Bench external ctypes include full 512-entry alias scan; no kernel/TLB claim.
    reset();state(7,2); p=7*4096
    cycles=[]
    for _ in range(7):
        start=time.perf_counter_ns()
        for i in range(10000):
            assert native["map"](s,t,3,p)==0
            assert native["protect"](s,t,3,2)==0
            assert native["unmap"](s,t,3,0)==0
        cycles.append((time.perf_counter_ns()-start)/10000)
    compare()
    print("BENCH map/protect/unmap triple 7x10000 median %.1f ns/cycle (includes host ctypes, excludes guest INVLPG)"%statistics.median(cycles),flush=True)

if __name__=="__main__":main()
