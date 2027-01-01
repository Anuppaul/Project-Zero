"""Execute the shipped allocator, lookup and name checker on a Linux x86-64 host."""
import ctypes as c,json,mmap,platform,random,struct,time
from components43i import HERE,build

def test():
    assert platform.machine()=='x86_64' and platform.system()=='Linux'
    code,info=build(196613)
    assert code==(HERE/'storage.bin').read_bytes() and info==(HERE/'components.json').read_bytes()
    meta=json.loads(info)
    memory=c.create_string_buffer(0x400000)
    ptr=c.addressof(memory)
    size=65536
    with mmap.mmap(-1,size,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,prot=mmap.PROT_READ|mmap.PROT_WRITE) as page:
        start=meta['first']
        page[start:start+len(code)]=code
        base=c.addressof(c.c_char.from_buffer(page))
        def entry(off,key):
            # SysV arguments = R15 private state and optional RSI component.
            # RBX and R15 preserved. The called routines make no firmware calls.
            head=bytes.fromhex('53 4157 4883ec08 4989ff e8')
            blob=head+struct.pack('<i',meta['symbols'][key]-off-len(head)-4)+bytes.fromhex('4883c408 415f 5b c3')
            page[off:off+len(blob)]=blob
            return c.CFUNCTYPE(c.c_uint,c.c_void_p,c.c_void_p)(base+off)
        reserve,find,component=[entry(i*64,k) for i,k in enumerate(['i_reserve','i_find','i_component'])]
        assert not c.CDLL(None).mprotect(c.c_void_p(base),c.c_size_t(size),mmap.PROT_READ|mmap.PROT_EXEC)
        def get(pos,fmt='I'):return struct.unpack_from('<'+fmt,memory,pos)[0]
        def put(pos,v,fmt='I'):struct.pack_into('<'+fmt,memory,pos,v)
        name=0x183028
        rows=0x1a0200
        samples=[b'a',b'z'*63,'নথি'.encode(),b'file.ext']
        invalid=[b'',b'@home',b'..',b'a/b',b'a\\b',b'a\0x',b'\x1f',b'\x7f',b'x'*64]
        for raw in samples+invalid:
            memory[name:name+64]=raw.ljust(64,b'\0')
            assert component(ptr,ptr+name)==int(raw in invalid)
        put(0x185038,ptr+name,'Q')
        memory[name:name+64]=b'file'.ljust(64,b'\0')
        rng=random.Random(4309)
        success=refusal=0
        for testno in range(2050):
            n=rng.randrange(1,129)
            spans=[]
            cursor=0
            for i in range(n):
                cursor+=rng.randrange(0,12)
                length=rng.randrange(1,16)
                spans.append((cursor,length))
                cursor+=length
            rng.shuffle(spans)
            limit=cursor+rng.randrange(0,16)
            if testno<2:
                spans=[(i,1) for i in reversed(range(1024))]
                limit=1025
            c.memset(ptr+rows,0,128*1024)
            updating=testno%2==1
            for i,(start,length) in enumerate(spans):
                struct.pack_into('<4I64s',memory,rows+i*128,1,start,length*4096,length,
                                 b'file' if updating and not i else str(i).encode())
            assert find(ptr,0)==0
            existing=get(0x185020,'Q')
            assert existing==(ptr+rows if updating else 0)
            put(0x185010,existing,'Q')
            amount=0 if testno<2 else rng.choice([0,1,4095,4096,4097,1048576,rng.randrange(1,65536)])
            put(0x18301c,amount);put(0x1a0030,limit)
            snapshot=memory[0x1a0000:rows+128*1024]
            occupied=bytearray(limit)
            for lo,n in spans:occupied[lo:lo+n]=b'x'*n
            pages=max(1,(amount+4095)//4096)
            expected=occupied.find(bytes(pages))
            if not updating and len(spans)==1024:expected=-1
            assert reserve(ptr,0)==int(expected<0)
            assert snapshot==memory[0x1a0000:rows+128*1024]
            if expected<0:refusal+=1
            else:
                success+=1
                assert get(0x185040)==expected and get(0x185028)==pages
                assert get(0x185000)==528+8*expected and get(0x185008)==4096*pages
                assert get(0x185010,'Q')==(existing or ptr+rows+len(spans)*128)
        print('PASS',success,refusal,'allocator successes and refusals, 13 name cases')
        start=time.perf_counter_ns()
        for _ in range(10000):find(ptr,0)
        print('HOST 10000 lookups ns/call',round((time.perf_counter_ns()-start)/10000,1))
if __name__=='__main__':test()
