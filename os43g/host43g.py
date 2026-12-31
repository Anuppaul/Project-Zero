"""Exercise the pure portions of the verified guest bytes on Linux x86-64."""
import ctypes as c,json,mmap,platform,random,struct,time
from components43g import components,code,lab

def test(body,metadata):
    if platform.machine()!='x86_64' or platform.system()!='Linux':raise RuntimeError('Linux x86-64 required')
    meta=json.loads(metadata)
    s=meta['symbols']
    pos=s['g_marker']-meta['code_rva']
    assert body[pos:pos+18]==bytes.fromhex('4883ec38 fc 41b8a0860100 41b900020000 e8')
    assert body[pos+22:pos+31][:5]==bytes.fromhex('4885c00f85')
    pair=bytes(range(16))
    pending=code.policy(pair,bytes(range(32)),b'test',bytes(reversed(range(32))),7)['pending']
    final=lab.native.claim(pair,False)
    scratch=c.create_string_buffer(0x350000)
    size=0x12000
    with mmap.mmap(-1,size,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                   prot=mmap.PROT_READ|mmap.PROT_WRITE) as page:
        def put(at,b):page[at:at+len(b)]=b
        def rel(at,op,dest):put(at,bytes([op])+struct.pack('<i',dest-at-5))
        put(meta['code_rva'],body)
        put(meta['spans'][0]['source'],pending)
        put(meta['spans'][-1]['source'],final)
        # SysV to internal source/destination/count convention.
        put(0,bytes.fromhex('89d1'))
        rel(2,0xe9,s['g_torn'])
        # Preserve the caller's R15 and supply a completed read in scratch.
        # Enter immediately after the call to g_read. Firmware I/O is tested in QEMU.
        put(32,bytes.fromhex('4157 4989ff'))
        rel(37,0xe8,64)
        put(42,bytes.fromhex('415f c3'))
        put(64,bytes.fromhex('4883ec38 fc 31c0'))
        rel(71,0xe9,s['g_marker']+22)
        address=c.addressof(c.c_char.from_buffer(page))
        if c.CDLL(None).mprotect(c.c_void_p(address),c.c_size_t(size),mmap.PROT_READ|mmap.PROT_EXEC):
            raise OSError('cannot protect verification pages')
        match=c.CFUNCTYPE(c.c_uint,c.c_char_p,c.c_char_p,c.c_uint)(address)
        marker=c.CFUNCTYPE(c.c_uint,c.c_void_p)(address+32)
        for expected in range(256):
            for actual in range(256):
                assert (match(bytes([expected]),bytes([actual]),1)==0)==(actual in (0,expected))
        print('PASS all 65536 expected/actual byte pairs')
        def check(phase,data):
            assert len(data)==512
            struct.pack_into('<I',scratch,0xe20,phase)
            scratch[0x190000:0x190200]=data
            result=marker(scratch)
            if phase==1:
                ok=not any(data) or (data[:40]==pending[:40] and all(x in (0,y) for x,y in zip(data,pending)))
            elif phase==2:ok=data==pending
            else:ok=all(x in (y,z) for x,y,z in zip(data,pending,final))
            assert result==(0 if ok else 0xffffffff),(phase,result,ok)
            assert scratch[0x1000:0x1200]==data
        count=0
        for phase in range(1,4):
            for i in range(513):
                check(phase,pending[:i]+bytes(512-i))
                check(phase,final[:i]+pending[i:])
                count+=2
            for i in range(512):
                for sample in (pending,final):
                    changed=bytearray(sample)
                    changed[i]^=1
                    check(phase,bytes(changed))
                    count+=1
        print('PASS',count,'marker comparisons across all cut positions and three NV phases')
        payload=random.Random(43).randbytes(1572864)
        for i in (0,511,512,524288,1048576,len(payload)-1):
            altered=bytearray(payload)
            altered[i]=1 if payload[i]!=1 else 2
            assert match(payload,bytes(altered),len(payload))==0xffffffff
        start=time.perf_counter()
        for _ in range(64):assert match(payload,payload,len(payload))==0
        elapsed=time.perf_counter()-start
        print('HOST payload comparison 64 x 1572864 bytes',round(elapsed,6),'s',round(96/elapsed,2),'MiB/s')

if __name__=='__main__':test(*components())
