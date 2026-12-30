"""Independent Linux host oracle for literal x86-64 task-space construction."""
import ctypes as C
from pathlib import Path
import random,statistics,struct,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os31-boot'))
from build import Bytes
from address_spaces import emit
P,N,STRIDE,REGION,SIZE=4096,10,0x6000,0x150000,0x1a0000
LENGTH=N*STRIDE
lib=C.CDLL(None,use_errno=True)
lib.mmap.restype=C.c_void_p
lib.mmap.argtypes=[C.c_void_p,C.c_size_t,C.c_int,C.c_int,C.c_int,C.c_long]
lib.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
lib.munmap.argtypes=[C.c_void_p,C.c_size_t]

def run():
    base=lib.mmap(None,SIZE,3,0x62,-1,0) # MAP_PRIVATE|MAP_ANON|MAP_32BIT
    assert base not in (None,-1,2**64-1) and base+SIZE<2**32
    p=base+0x10000;root=p+0x123000;dest=p+REGION
    assert dest+LENGTH+P<=base+SIZE
    def build(labels):
        b=Bytes();b.l('entry')
        b.h('4157 4989ff');b.r('e8','task_spaces_init');b.h('415f c3')
        body_start=len(b.raw);emit(b);runtime_len=len(b.raw)-body_start
        for i,rva in enumerate(labels):b.labels[f'user_code_{i}']=rva
        code=b.finish();assert len(code)<P
        assert lib.mprotect(base+P,P,3)==0
        C.memmove(base+P,code,len(code))
        assert lib.mprotect(base+P,P,5)==0
        return C.CFUNCTYPE(C.c_long,C.c_void_p)(base+P),runtime_len
    try:
        labels=[0x2000+P*i for i in range(N)]
        f,native_len=build(labels);assert native_len==1443
        rng=random.Random(31);before=rng.randbytes(P);after=rng.randbytes(P)
        C.memmove(dest-P,before,P);C.memmove(dest+LENGTH,after,P)
        def check_guards():
            assert C.string_at(dest-P,P)==before
            assert C.string_at(dest+LENGTH,P)==after
        for access in (0,0x20):
            kernel=(p+0x124000)|3|access
            C.memmove(root,struct.pack('<Q',kernel),8)
            for trial in range(20):
                junk=rng.randbytes(LENGTH);C.memmove(dest,junk,LENGTH)
                assert f(p)==0;expected=bytearray(LENGTH)
                for task in range(N):
                    off=task*STRIDE;addr=dest+off
                    for pos,val in ((0,kernel),(8,(addr+0x1000)|7),
                        (0x1000,(addr+0x2000)|7),(0x2000,(addr+0x3000)|7),
                        (0x3000,(base+labels[task])|5),(0x3008,(addr+0x4000)|7|(1<<63)),
                        (0x3018,(addr+0x5000)|7|(1<<63)),(0x4000,p),(0x4008,task)):
                        struct.pack_into('<Q',expected,off+pos,val)
                assert C.string_at(dest,LENGTH)==expected
                assert C.c_uint64.from_address(root).value==kernel;check_guards()
            for bad in (0,1,7,0xffffffffffffffff,(p+0x124000)|7):
                C.memmove(root,struct.pack('<Q',bad),8);C.memmove(dest,junk,LENGTH)
                assert f(p)==-22 and C.string_at(dest,LENGTH)==junk
                assert C.c_uint64.from_address(root).value==bad;check_guards()
            C.memmove(root,struct.pack('<Q',kernel),8)
            for bad in (p+1,p+4095,0xfff00000):
                assert f(bad)==-22 and C.string_at(dest,LENGTH)==junk;check_guards()
        # Late invalid label proves rejection precedes every destination write.
        for bad in (labels[-2],labels[-1]+1,0x10000,0x11000):
            f,_=build(labels[:-1]+[bad])
            assert f(p)==-22 and C.string_at(dest,LENGTH)==junk;check_guards()
        print(f'PASS 40 exact native comparisons of all {LENGTH} bytes; 20 atomic invalid root/base/code refusals; guards and kernel entry unchanged')
        f,_=build(labels)
        for _ in range(1000):assert f(p)==0
        samples=[]
        for _ in range(7):
            t=time.perf_counter_ns()
            for i in range(1000):assert f(p)==0
            samples.append((time.perf_counter_ns()-t)/1000)
        print(f'Native {native_len} bytes, all 10 roots: median {statistics.median(samples):.0f} ns/call over 7x1000 host ctypes calls')
    finally:assert lib.munmap(base,SIZE)==0

if __name__=='__main__':run()
