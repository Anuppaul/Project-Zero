"""Execute the literal adapter against a controlled EFI table and captured replies."""
import ctypes as C,mmap,struct,statistics,time
import native43b as n

# Independent captures from swtpm 0.7.1, SHA-256, lab handle 01505a31.
CAP=bytes.fromhex('80010000001b0000000001000000060000000100000100322e3000')
PUBLIC=bytes.fromhex('80010000003e00000000000e01505a31000b22020012000000080022000b'
                     'f336563bf17a71323464df8c755636121cb79103690426f2040802fcd5f3d1a4')
READ=bytes.fromhex('80020000001d000000000000000a000800000000000000010000010000')
INCREMENT=bytes.fromhex('80020000001300000000000000000000010000')

def main():
    a=n.Bytes();h,L,r=a.h,a.l,a.r
    for mode in ('read','increment'):
        L('entry_'+mode)
        h('4156 4157 53 4883ec20 4989ff 4989f6 4889d3')
        r('e8','counter_'+mode)
        h('488913 4883c420 5b 415f 415e c3')
    L('locate')
    h('488b01 498907 488b4108 49894708 498d8740000000 498900 31c0 c3')
    L('submit')
    h('458b5710 4181fa00060000');r('0f83','error')
    h('4883fa40');r('0f87','error')
    h('4181f900020000');r('0f85','error')
    h('488b442428 56 57 fc 4c89c6 4b8dbc1700100000 4889d1 f3a4')
    h('4b8db41700200000 4889c7 b900020000 f3a4 5f 5e')
    h('4181471000020000 453b5714');r('0f84','error')
    h('31c0 c3')
    L('error');h('b801000000 c3')
    n.emit(a)
    raw=a.finish()
    assert raw.endswith((n.HERE/'counter.bin').read_bytes())
    mem=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE)
    mem.write(raw)
    ptr=C.addressof(C.c_char.from_buffer(mem))
    assert C.CDLL(None).mprotect(C.c_void_p(ptr),C.c_size_t(len(raw)),5)==0
    def address(label):return ptr+a.labels[label]-0x1000
    state=C.create_string_buffer(0x224000)
    bs=C.create_string_buffer(0x148)
    struct.pack_into('<I',bs,12,0x148)
    struct.pack_into('<Q',bs,0x140,address('locate'))
    struct.pack_into('<Q',state,0x58,address('submit'))
    fn=C.CFUNCTYPE(C.c_uint64,C.c_void_p,C.c_void_p,C.POINTER(C.c_uint64))
    val=C.c_uint64()
    at=C.addressof(state)
    rounds=0
    for mode,last in [('read',READ),('increment',INCREMENT)]:
        invoke=fn(address('entry_'+mode))
        req=(n.FAMILY,n.NV_PUBLIC,n.COMMANDS[mode])
        def test(cap=CAP,pub=PUBLIC,phase=4,fail=-1):
            nonlocal rounds
            C.memset(at+4096,0,4096)
            struct.pack_into('<Ii',state,16,0,fail*512)
            struct.pack_into('<II',state,n.PHASE,0,0)
            for i,response in enumerate((cap,pub,last)):
                C.memmove(at+8192+i*512,response.ljust(512,b'\0'),512)
            val.value=999
            rc=invoke(state,bs,C.byref(val))
            ok=phase==4 and fail==-1
            assert (rc,val.value)==(int(not ok),int(ok and mode=='read')),(mode,phase,fail,rc,val.value)
            assert struct.unpack_from('<II',state,n.PHASE)==(phase,int(phase==4))
            count=struct.unpack_from('<I',state,16)[0]//512
            assert count==phase-1 and C.string_at(at,16)==n.GUID
            for i in range(3):
                assert C.string_at(at+4096+i*512,512)==(req[i] if i<count else b'').ljust(512,b'\0')
            rounds+=1
        test()
        test(cap=CAP[:10]+b'\0'+CAP[11:])
        for i in range(len(CAP)):
            buf=bytearray(CAP);buf[i]^=2
            test(cap=bytes(buf),phase=2)
        for i in range(len(PUBLIC)):
            buf=bytearray(PUBLIC);buf[i]^=1
            test(pub=bytes(buf),phase=3)
        for i in range(3):test(fail=i,phase=i+2)
        test()
        elapsed=[]
        for trial in range(7):
            start=time.perf_counter_ns()
            for _ in range(5000):
                struct.pack_into('<I',state,16,0)
                assert invoke(state,bs,C.byref(val))==0
            elapsed.append(round((time.perf_counter_ns()-start)/5000))
        print(mode,'synthetic EFI ns/call including host bridge and reset',elapsed,'median',statistics.median(elapsed))
    assert rounds==190
    print('PASS',rounds,'native CPU cases, request sequence, family and NV public checks, EFI errors and cleared results')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    main()
