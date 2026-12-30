"""Actual CPU predicate tests; external independent enumeration."""
import ctypes as C,mmap,itertools
from tpm_probe import Bytes
from epoch_gate import emit
a=Bytes();a.l('entry')
a.h('4883ec28 4189d0 4889f2 4889f9');a.r('e8','anchor_gate');a.h('4883c428 c3');emit(a)
raw=a.finish();m=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(raw)
ptr=C.addressof(C.c_char.from_buffer(m));assert C.CDLL(None).mprotect(C.c_void_p(ptr),C.c_size_t(len(raw)),mmap.PROT_READ|mmap.PROT_EXEC)==0
f=C.CFUNCTYPE(C.c_int64,C.c_uint64,C.c_uint64,C.c_uint32)(ptr)
cases=0
for epoch,counter,mode in itertools.product([0,1,2,3,4,2**64-1],[0,1,2,3,4,2**64-1],[0,1,2,0xffffffff]):
    expected=0 if (mode==0 and epoch in (1,2,3) and counter==epoch) or (mode==1 and (counter,epoch) in ((1,2),(2,3))) else -13
    assert f(epoch,counter,mode)==expected,(epoch,counter,mode)
    cases+=1
print('PASS native bounded monotonic epoch admission predicate:',cases,'cases; raw older epochs refused when compared to trusted counter')
