"""External Linux test boundary for signed application functions."""
from layout44ae2 import *
import mmap,ctypes as ct
class Test:
    def __init__(self,emit,entries):
        a=Bytes()
        for label in entries:
            a.l('test_'+label)
            a.h('53 55 4154 4155 4156 4157 4889fd')
            a.r('e8',label)
            a.h('415f 415e 415d 415c 5d 5b c3')
        emit(a)
        buf=a.finish()
        self.code=mmap.mmap(-1,len(buf),prot=3)
        self.code.write(buf)
        p=ct.addressof(ct.c_char.from_buffer(self.code))
        assert ct.CDLL(None).mprotect(ct.c_void_p(p),len(buf),5)==0
        self.mem=mmap.mmap(-1,0xe01000,prot=3)
        self.base=ct.addressof(ct.c_char.from_buffer(self.mem))+0x200000
        self.arena=self.mem
        self.mem=memoryview(self.arena)[0x200000:]
        self.f={n:ct.CFUNCTYPE(ct.c_int,ct.c_void_p)(p+a.labels['test_'+n]-a.labels['test_'+entries[0]]) for n in entries}
    def put(self,off,b):self.mem[off:off+len(b)]=b
    def run(self,key):return self.f[key](self.base)
