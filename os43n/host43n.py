"""Unprivileged execution of the linked volume routines on Linux x86-64."""
import ctypes as c,hashlib,struct,mmap,platform,random,time
from components43n import build,inspect,j,HERE
from components43h import text
def run():
    assert platform.machine()=='x86_64' and platform.system()=='Linux'
    img,l,size=build()
    assert inspect(img,l,size)[0]==(HERE/'volume.bin').read_bytes()
    state=c.create_string_buffer(j.abi.LIMIT)
    ptr=c.addressof(state)
    def put(at,n):struct.pack_into('<I',state,at,n)
    def get(at):return struct.unpack_from('<I',state,at)[0]
    limit=1<<20
    with mmap.mmap(-1,limit,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,prot=mmap.PROT_READ|mmap.PROT_WRITE) as page:
        base=c.addressof(c.c_char.from_buffer(page))
        end=l['j_limit']
        page[4096:end]=text(img,4096,end-4096)
        def entry(num,tag):
            # SysV stub supplies state, streaming context and page count.
            at=num*64
            head=bytes.fromhex('53 55 4156 4157 4889fd 4989ff 4c8db7'+j.d(j.HASH)+'89f0 e8')
            blob=head+struct.pack('<i',l['j_'+tag]-at-len(head)-4)+bytes.fromhex('415f 415e 5d 5b c3')
            page[at:at+len(blob)]=blob
            return c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_uint)(base+at)
        feed,finish,names,locate,listing=[entry(i,k) for i,k in enumerate(['feed','finish_hash','validate_name','locate','list'])]
        allocate,edit=[entry(i+5,k) for i,k in enumerate(['allocate','edit'])]
        # Run the same clamp and full-width product used by the live panel.
        scale=bytes.fromhex('39c80f47c1ba7e010000f7e2f7f1')
        shell=(HERE/'shell.bin').read_bytes()
        assert shell.count(scale)==1
        at=7*64
        bar=bytes.fromhex('89f8 89f1')+scale+b'\xc3'
        page[at:at+len(bar)]=bar
        width=c.CFUNCTYPE(c.c_uint,c.c_uint,c.c_uint)(base+at)
        assert not c.CDLL(None).mprotect(c.c_void_p(base),c.c_size_t(limit),mmap.PROT_READ|mmap.PROT_EXEC)
        samples=0
        split=0xffffffff//382
        for total in (1,32,32769,split,split+1,536856761,0xffffffff):
            for completed in (0,1,total//2,total-1,total,0xffffffff):
                assert width(completed,total)==min(completed,total)*382//total
                samples+=1
        print('PASS progress bar products',samples)
        # No extent fits in the deliberately empty pool, so the real
        # allocator must return ENOSPC before reaching any privileged I/O.
        rng=random.Random(4311)
        lengths=[0,1,4095,4096,4097,(64<<20)-1,64<<20,(64<<20)+1,1<<31,0xfffff000,0xfffff001,0xffffffff]
        lengths.extend(rng.randrange(1<<32) for _ in range(4096))
        for n in lengths:
            put(j.DESIRED,n);put(j.BUDGET,32)
            assert allocate(ptr,0)==-28
            assert get(j.NEED)==max(1,(n+4095)//4096),(n,get(j.NEED))
        struct.pack_into('<Q',state,j.ROW,ptr+j.ENT)
        def q(at,n):struct.pack_into('<Q',state,at,n)
        def u64(at):return struct.unpack_from('<Q',state,at)[0]
        put(j.ENT,2);put(j.ENT+12,1);put(j.ENT+120,1);put(j.OP,37)
        count=0
        for length in [2**32,2**32+7,2**63,2**64-1]+[rng.randrange(1<<32,1<<64) for _ in range(4096)]:
            at=length&~63
            q(j.ENT+112,length);q(j.IN+40,at)
            for size in [0,1,62,63,64,65]:
                count+=1
                put(j.IN+64,size);put(j.BUDGET,32)
                expected=-22 if size>64 or at+size>=1<<64 else -28
                assert edit(ptr,0)==expected
                if expected==-28:assert u64(j.DESIRED)==at+size
        print('PASS native lengths',len(lengths),'wide end-window cases',count)
        rng=random.Random(4310)
        total=0
        for n in [1,2,15,16,17,255,256,257,513,16384]:
            pagebytes=rng.randbytes(4096)
            state[j.BUF:j.BUF+4096]=pagebytes
            state[j.HASH:j.HASH+32]=text(img,l['j_iv'],32)
            t=time.perf_counter()
            for _ in range(n):feed(ptr,0)
            finish(ptr,n)
            elapsed=time.perf_counter()-t
            total+=n
            assert state[j.HASH:j.HASH+32]==hashlib.sha256(pagebytes*n).digest()
        print('PASS streaming',total,'pages, 64 MiB host MiB/s',round(64/elapsed,2))
        # Exercise the full padded range without allocating a 4 GiB array.
        # The last page contains 4095 payload bytes followed by one pad byte.
        state[j.HASH:j.HASH+32]=text(img,l['j_iv'],32)
        reference=hashlib.sha256()
        batch=pagebytes*256
        for _ in range(4095):
            reference.update(batch)
            for _ in range(256):feed(ptr,0)
        for _ in range(255):
            reference.update(pagebytes)
            feed(ptr,0)
        last=pagebytes[:-1]+b'\0'
        state[j.BUF:j.BUF+4096]=last
        reference.update(last)
        feed(ptr,0)
        prefix_state=state[j.HASH:j.HASH+32]
        finish(ptr,1048576)
        assert state[j.HASH:j.HASH+32]==reference.digest()
        print('PASS host padded stream',4294967295,1048576,reference.hexdigest())
        # Continue with 2,048 adjacent materialized 4,032-byte suffixes.
        # This tests the authenticated encoding on the host, outside NVMe.
        state[j.HASH:j.HASH+32]=prefix_state
        logical=1<<32
        for i in range(2048):
            suffix=struct.pack('<Q56x',logical)+pagebytes[:4032]
            reference.update(suffix)
            state[j.BUF:j.BUF+4096]=suffix
            feed(ptr,0)
            logical+=4032
        finish(ptr,1048576+2048)
        assert state[j.HASH:j.HASH+32]==reference.digest()
        print('PASS host wide extent',logical,(1048576+2048)*4096,reference.hexdigest())
        for raw in [b'',b'.',b'..',b'@home',b'a/b',b'a\\b',b'a\x00b',b'z'*64,b'a\x7f',b'a\x1f',b'x'*63,'বাংলা'.encode(),b'x']:
            state[j.NAME:j.NAME+len(raw)]=raw
            put(j.IN+64,len(raw))
            assert names(ptr,0)==(0 if raw in (b'x'*63,'বাংলা'.encode(),b'x') else -22)
        put(j.OP,36)
        for i in range(1024):
            name=b'@home' if i==0 else str(i).encode()
            struct.pack_into('<4I64s',state,j.ENT+i*128,1,i,i+1,1,name)
        for idx in range(1023):
            put(j.IN+8,idx)
            assert not locate(ptr,0)
            assert struct.unpack_from('<Q',state,j.ROW)[0]==ptr+j.ENT+(idx+1)*128
            assert not listing(ptr,0)
            assert get(j.OUT+28)==1023 and get(j.OUT+32)==idx+2
            start=max(1,idx-4)
            assert state[j.OUT+48:j.OUT+480]==b''.join(struct.pack('<Q64s',i+1,str(i).encode()) for i in range(start,start+6))
        put(j.IN+8,1023)
        assert listing(ptr,0)==-5 and locate(ptr,0)==-5
        for raw in (b'1',b'1023'):
            state[j.NAME:j.NAME+len(raw)]=raw
            put(j.IN+64,len(raw))
            assert names(ptr,0)==-17
        print('PASS 15 name checks, 1024 occupied rows with protected home, 1023 selections and index refusal')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
