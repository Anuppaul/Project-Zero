"""Run the two pure guest routines on Linux x86-64 with fresh verified bytes."""
from components43f import components
import ctypes as c,json,mmap,platform,random,zlib,time

def test(code,meta):
    if platform.machine()!='x86_64' or platform.system()!='Linux':raise RuntimeError('Linux x86-64 required')
    s=json.loads(meta)['symbols']
    offset=s['gpt_match']-s['gpt_crc']
    assert offset==47
    # SysV arguments to internal guest registers, tail jump into the same bytes.
    page=mmap.PAGESIZE
    crc=bytes.fromhex('89f1 4889fe')
    match=bytes.fromhex('4189c8 89d1')
    assert len(code)+64<=page
    with mmap.mmap(-1,page,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                   prot=mmap.PROT_READ|mmap.PROT_WRITE) as mem:
        mem[64:64+len(code)]=code
        for start,shim,target in [(0,crc,64),(16,match,64+offset)]:
            jump=target-start-len(shim)-5
            mem[start:start+len(shim)+5]=shim+b'\xe9'+jump.to_bytes(4,'little',signed=True)
        address=c.addressof(c.c_char.from_buffer(mem))
        if c.CDLL(None).mprotect(c.c_void_p(address),c.c_size_t(page),mmap.PROT_READ|mmap.PROT_EXEC):
            raise OSError('cannot protect verification page')
        ptr,u=c.c_char_p,c.c_uint
        checksum=c.CFUNCTYPE(u,ptr,u)(address)
        compare=c.CFUNCTYPE(u,ptr,ptr,u,u)(address+16)
        rand=random.Random(43)
        tests=[b'123456789',bytes(92),bytes(16384)]+[rand.randbytes(n) for n in range(1,513)]
        for b in tests:assert checksum(b,len(b))==zlib.crc32(b)
        print('PASS IEEE CRC-32',len(tests),'cases')
        trials=0
        for a in range(256):
            for b in range(256):
                for budget in [0,1]:
                    expected=b==0 or (a^b).bit_count()<=budget
                    assert compare(bytes([a]),bytes([b]),1,budget)==int(not expected)
                    trials+=1
        for size in [8,72,492,512,16128]:
            original=rand.randbytes(size)
            assert compare(original,bytes(size),size,0)==0
            for budget in [0,1]:
                for flips in range(3):
                    damaged=bytearray(original)
                    for i in range(flips):
                        damaged[i]^=2 if original[i]!=2 else 1
                    assert compare(original,bytes(damaged),size,budget)==int(flips>budget)
                    trials+=1
        print('PASS signed-byte comparison',trials,'cases and five full erasures')
        buf=rand.randbytes(16384)
        expected=zlib.crc32(buf)
        n=256
        t=time.perf_counter()
        for _ in range(n):assert checksum(buf,len(buf))==expected
        elapsed=time.perf_counter()-t
        print('HOST CRC',n,'x',len(buf),'bytes',round(elapsed,6),'s',round(n*len(buf)/elapsed/1048576,3),'MiB/s')

if __name__=='__main__':test(*components())
