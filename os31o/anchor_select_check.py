"""Execute the emitted bytes on the CPU, then check exact recovery states.
The independent libtpms test is external, not an integrated VM witness.
"""
import ctypes as C,itertools,mmap
from tpm_probe import Bytes
from anchor_select import emit
a=Bytes()
# SysV caller to Microsoft x64 callee, no executable writable mapping.
a.l('entry');a.h('4883ec28 4989d0 4889f2 4889f9')
a.r('e8','anchor_select');a.h('4883c428 c3');emit(a)
code=a.finish()
m=mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(code)
ptr=C.addressof(C.c_char.from_buffer(m))
assert C.CDLL(None).mprotect(C.c_void_p(ptr),C.c_size_t(len(code)),mmap.PROT_READ|mmap.PROT_EXEC)==0
native=C.CFUNCTYPE(C.c_int64,C.c_uint64,C.c_uint64,C.c_uint64)(ptr)
valid={(1,0):{1},(1,2):{1,2},(3,2):{2,3}}
values=[0,1,2,3,4,0x8000000000000000,0xffffffffffffffff]
cases=0
for x,y,c in itertools.product(values,repeat=3):
    expected=c if c in valid.get((x,y),set()) else -13
    assert native(x,y,c)==expected,(x,y,c,expected)
    cases+=1
print('PASS actual native selector',len(code),'bytes',cases,'Cartesian cases')
for a0,b0,c0,a1,b1,c1 in [(1,0,1,1,2,2),(1,2,2,3,2,3)]:
    # before write, staged disk before TPM advance, committed disk + counter
    assert native(a0,b0,c0)==c0
    assert native(a1,b1,c0)==c0
    assert native(a1,b1,c1)==c1
    assert native(a0,b0,c1)==-13
    print('PASS native state selection: epoch',c0,'->',c1,'old/staged/committed/replayed')
print('NOT end-to-end crash qualification: authenticated transport and durable ordering not exercised')
