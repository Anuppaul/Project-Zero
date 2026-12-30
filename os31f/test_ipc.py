"""External host native init/ready-gate corruption oracle.

Does not call privileged dispatcher or pretend that synthetic state is an
IPC execution. Actual dispatcher and audit semantics are tested in QEMU.
"""
import ctypes as C
import mmap,statistics,struct,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os31-boot'))
from build import Bytes
from ipc import emit

P=4096;CTL=0x18c000;LEN=0x6000

def run():
    b=Bytes()
    # R15 is the private report base; wrapper preserves host callee-save.
    for name in ('ipc_init','ipc_verify'):
        b.l('wrap_'+name);b.h('4157 4989ff');b.r('e8',name);b.h('415f c3')
    start=len(b.raw);emit(b);native_size=len(b.raw)-start
    b.l('panic');b.h('0f0b');code=b.finish();assert len(code)<=P
    with mmap.mmap(-1,P,prot=mmap.PROT_READ|mmap.PROT_WRITE) as mem, mmap.mmap(-1,CTL+LEN+P) as state:
        mem[:len(code)]=code
        base=C.addressof(C.c_char.from_buffer(mem));p=C.addressof(C.c_char.from_buffer(state))
        libc=C.CDLL(None,use_errno=True);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
        assert libc.mprotect(base,P,mmap.PROT_READ|mmap.PROT_EXEC)==0
        F=C.CFUNCTYPE(C.c_long,C.c_void_p)
        init=F(base+b.labels['wrap_ipc_init']-0x1000);verify=F(base+b.labels['wrap_ipc_verify']-0x1000)
        # Nonzero destination proves initialization actually clears all pages.
        state[CTL+8:CTL+LEN]=b'\xa5'*(LEN-8)
        state[CTL-P:CTL]=b'\x17'*P;state[CTL+LEN:]=b'\x71'*P
        assert init(p)==0
        expected=bytearray(LEN);expected[:8]=b'PZIPC001'
        for off,vals in ((0x1000,(1,6,1)),(0x1080,(1,2,1)),(0x2000,(0,0,1)),(0x2100,(0,0,1))):
            struct.pack_into('<'+str(len(vals))+'Q',expected,off,*vals)
        assert state[CTL:CTL+LEN]==expected
        assert verify(p)==-22
        # Synthetic state tests only the native ready gate's field/zero/ordinal
        # predicates; full audit transaction replay is the separate VM oracle.
        for off,vals in ((8,(1,)),(0x1000,(2,6,0)),(0x2000,(0,0,5,4,2,2)),
                         (0x2100,(2,0,3,2,2,0)),(0x3000,(1,))):
            struct.pack_into('<'+str(len(vals))+'Q',expected,off,*vals)
        state[CTL:CTL+LEN]=expected
        assert verify(p)==0
        for offset in (0,8,16,24,0x1000,0x1008,0x1010,0x1080,0x1088,0x1090,0x1100,
                       0x2000,0x2008,0x2010,0x2018,0x2020,0x2028,0x2040,0x2100,0x2110,
                       0x2180,0x2200,0x3000,0x3060,0x5fff):
            off=CTL+offset;val=state[off];state[off]=val^0x80
            assert verify(p)==-22,hex(offset)
            assert state[off]==(val^0x80)
            state[off]=val
        assert state[CTL-P:CTL]==b'\x17'*P and state[CTL+LEN:]==b'\x71'*P
        assert state[CTL:CTL+LEN]==expected and verify(p)==0
        samples=[]
        for _ in range(7):
            t=time.perf_counter_ns()
            for i in range(1000):assert verify(p)==0
            samples.append((time.perf_counter_ns()-t)/1000)
        print(f'PASS native init exact {LEN} bytes; synthetic ready-gate accepted and 25 corruption refusals, neighbors unchanged')
        print(f'Native runtime {native_size} bytes; synthetic verify median {statistics.median(samples):.0f} ns over 7x1000 ctypes calls')

if __name__=='__main__':run()
