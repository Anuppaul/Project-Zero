"""External native test of exact unprivileged descriptor builder, not LGDT/LTR/LIDT."""
import ctypes as C
import mmap
import pathlib
import struct
import sys
import time
import statistics

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os31-boot'))
from build import Bytes
import descriptors as d

PAGE=4096
def addr(buf):return C.addressof(C.c_char.from_buffer(buf))
lib=C.CDLL(None,use_errno=True)
lib.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
lib.mprotect.restype=C.c_int
def protect(p,n,mode):
    assert lib.mprotect(p,n,mode)==0,C.get_errno()
def main():
    a=Bytes()
    # External native wrapper: RDI->R15, preserve previous R15, exact builder.
    # The wrapper deliberately never invokes privileged descriptor_init.
    a.l('test_wrapper');a.h('4157 4989ff')
    a.r('e8','descriptor_build');a.h('415f c3')
    d.emit(a)
    for name in [*(f'exc_{i}' for i in range(32)),*(f'irq_{i}' for i in range(16)),'unexpected_vector']:
        a.l(name);a.h('c3')
    code=a.finish()
    executable=mmap.mmap(-1,PAGE,prot=3);text=addr(executable)
    executable.write(code);protect(text,PAGE,5)
    fn=C.CFUNCTYPE(C.c_int64,C.c_uint64)(text)
    # Keep three distinct virtual base allocations live simultaneously.
    regions=[mmap.mmap(-1,d.DIAG+PAGE,prot=3) for _ in range(3)]
    bases=[addr(region) for region in regions];assert len(set(bases))==3
    def check(base):
        expected_gdt=bytearray(PAGE)
        struct.pack_into('<QQ',expected_gdt,8,0x00af9b000000ffff,0x00cf93000000ffff)
        tb=base+d.TSS
        struct.pack_into('<HHBBBBII',expected_gdt,24,103,tb&0xffff,(tb>>16)&0xff,0x89,
                         0,(tb>>24)&0xff,tb>>32,0)
        struct.pack_into('<HQ',expected_gdt,64,39,base+d.GDT)
        struct.pack_into('<HQ',expected_gdt,80,4095,base+d.IDT)
        expected_tss=bytearray(PAGE)
        for field,top in ((4,0x13a000),(36,0x13f000),(44,0x144000),(52,0x149000)):
            struct.pack_into('<Q',expected_tss,field,base+top)
        struct.pack_into('<H',expected_tss,102,104)
        expected_idt=bytearray(PAGE)
        for v in range(256):
            if v>=48:target,ist='unexpected_vector',1
            elif v>=32:target,ist=f'irq_{v-32}',0
            else:target,ist=f'exc_{v}',{8:2,2:3}.get(v,1)
            handler=text+a.labels[target]-0x1000
            struct.pack_into('<HHBBHII',expected_idt,v*16,handler&0xffff,8,ist,0x8e,
                             (handler>>16)&0xffff,handler>>32,0)
        assert C.string_at(base+d.GDT,PAGE)==expected_gdt,'GDT bytes mismatch'
        assert C.string_at(base+d.IDT,PAGE)==expected_idt,'IDT bytes mismatch'
        assert C.string_at(base+d.TSS,PAGE)==expected_tss,'TSS bytes mismatch'
    for base in bases:
        C.memset(base+d.GDT,0xA5,3*PAGE)
        protect(base,d.GDT,0)
        protect(base+d.DIAG,PAGE,0)
        assert fn(base)==0
        check(base)
    print('PASS 3 exact guard-bounded native GDT/TSS/IDT constructions with distinct bases;',
          '768 independent exact gate encodings; all reserved bytes and limits compared')
    ts=[]
    for _ in range(7):
        t=time.perf_counter_ns()
        for i in range(10000):assert fn(bases[0])==0
        ts.append((time.perf_counter_ns()-t)/10000)
    check(bases[0])
    print('BENCH 70,000 native descriptor builder calls via ctypes median',round(statistics.median(ts)),'ns/call')
    print('Privileged descriptor_init is intentionally not invoked by this userspace test.')
if __name__=='__main__':main()
