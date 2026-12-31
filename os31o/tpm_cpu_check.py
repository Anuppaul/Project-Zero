"""Execute actual literal TPM response parser with independent wire fixtures."""
import ctypes as C,mmap,struct,random
from tpm_probe import Bytes,emit_response
def main():
    a=Bytes()
    # Host SysV: rdi buffer, esi mode, edx capacity, rcx result ptr.
    # Native MS x64 bridge preserves result ptr across call.
    a.l('entry');a.h('53 4883ec20 4889cb 4189d0 89f2 4889f9')
    a.r('e8','tpm_parse');a.h('488913 4883c420 5b c3')
    emit_response(a)
    raw=a.finish()
    mem=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE);mem.write(raw)
    ptr=C.addressof(C.c_char.from_buffer(mem))
    assert C.CDLL(None).mprotect(C.c_void_p(ptr),C.c_size_t(len(raw)),mmap.PROT_READ|mmap.PROT_EXEC)==0
    f=C.CFUNCTYPE(C.c_uint64,C.c_void_p,C.c_uint32,C.c_uint32,C.POINTER(C.c_uint64))(ptr)
    count=0
    def check(wire,mode,status,value=0,cap=None):
        nonlocal count
        b=C.create_string_buffer(wire);out=C.c_uint64(0xffffffffffffffff)
        code=f(b,mode,len(wire) if cap is None else cap,C.byref(out))
        assert (code,out.value)==(status,value),(wire.hex(),mode,code,out.value,status,value,cap)
        count+=1
    def reply(data):return struct.pack('>HIII',0x8002,19+len(data),0,len(data))+data+bytes.fromhex('0000010000')
    zero=reply(b'');check(zero,0,0)
    for n in [0,1,2,255,256,2**32,2**63,2**64-1]+[random.Random(i).getrandbits(64) for i in range(32)]:
        b=reply(struct.pack('>HQ',8,n));check(b,1,0,n)
    for mode,wire in [(0,zero),(1,reply(struct.pack('>HQ',8,123)))]:
        for size in range(len(wire)):check(wire,mode,1,cap=size)
        # Every non-counter field is canonical, including session trailer.
        for off in range(len(wire)):
            if mode==1 and 16<=off<24:continue
            bad=bytearray(wire);bad[off]^=1;check(bytes(bad),mode,1)
        check(wire,2,1);check(wire,0xffffffff,1)
    # Captured password responses from a disposable libtpms 0.9.2 instance.
    # Preserve these separately so a synthetic builder cannot silently
    # normalize both the expected and actual session attributes.
    for mode,wire in enumerate(('80020000001300000000000000000000010000',
                               '80020000001d000000000000000a000800000000000000010000010000')):
        captured=bytes.fromhex(wire)
        check(captured,mode,0,mode)
        check(captured[:-5]+bytes(5),mode,1)
    print('PASS literal native TPM response parser:',count,'cases (exact framing, counter endian, malformed lengths, status, session fields, mode)')
if __name__=='__main__':main()
