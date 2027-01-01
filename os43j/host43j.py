"""Unprivileged execution of the linked volume routines on Linux x86-64."""
import ctypes as c,hashlib,struct,mmap,platform,random,time
from components43j import build,inspect,j,HERE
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
            head=bytes.fromhex('53 4156 4157 4989ff 4c8db7'+j.d(j.HASH)+'89f0 e8')
            blob=head+struct.pack('<i',l['j_'+tag]-at-len(head)-4)+bytes.fromhex('415f 415e 5b c3')
            page[at:at+len(blob)]=blob
            return c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_uint)(base+at)
        feed,finish,names,locate,listing=[entry(i,k) for i,k in enumerate(['feed','finish_hash','validate_name','locate','list'])]
        assert not c.CDLL(None).mprotect(c.c_void_p(base),c.c_size_t(limit),mmap.PROT_READ|mmap.PROT_EXEC)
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
            assert state[j.OUT+64:j.OUT+472]==b''.join(struct.pack('<I64s',i+1,str(i).encode()) for i in range(start,start+6))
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
