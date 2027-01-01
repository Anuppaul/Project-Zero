"""Exercise the same GPT builder in process, including the 32-bit LBA boundary."""
import ctypes as c,json,mmap,platform,struct,random,time,zlib
from components43h import components,code

def run(body,scan,info):
    if platform.machine()!='x86_64' or platform.system()!='Linux':raise RuntimeError('Linux x86-64 required')
    meta=json.loads(info)
    symbols=meta['symbols']
    seed=code.g.media.make(b'MZ',True)
    front=bytes(seed[512:17408])
    rear=bytes(seed[-16896:])
    protective=bytes(seed[:512])
    templates={'pmbr':protective,'front':front,'rear':rear}
    scratch=c.create_string_buffer(0x350000)
    size=0x12000
    with mmap.mmap(-1,size,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                   prot=mmap.PROT_READ|mmap.PROT_WRITE) as page:
        def put(at,b):page[at:at+len(b)]=b
        put(meta['first'],body)
        for key,data in templates.items():put(symbols['template_part_'+key],data)
        # Save R15. Map the SysV state pointer and measured LastBlock to R15
        # and RCX. Signed LastBlock is already in RDX. No EFI calls are made.
        put(0,bytes.fromhex('4157 4989ff 4889f1 e8')+struct.pack('<i',symbols['h_plan']-13)+bytes.fromhex('415f c3'))
        address=c.addressof(c.c_char.from_buffer(page))
        if c.CDLL(None).mprotect(c.c_void_p(address),c.c_size_t(size),mmap.PROT_READ|mmap.PROT_EXEC):
            raise OSError('cannot protect verification pages')
        make=c.CFUNCTYPE(c.c_uint,c.c_void_p,c.c_uint64,c.c_uint64)(address)
        def valid(n):
            assert make(scratch,n-1,n-1)==0
            assert struct.unpack_from('<Q',scratch,0xe58)[0]==n-33
            pmbr=bytearray(protective)
            struct.pack_into('<I',pmbr,458,min(n-1,0xffffffff))
            assert scratch[0x320000:0x320200]==pmbr
            for template,offset,base,here,other,table in [
                (front,0x320200,0,1,n-1,2),(rear,0x324400,16384,n-1,1,n-33)]:
                expected=bytearray(template)
                struct.pack_into('<4Q',expected,base+24,here,other,34,n-34)
                struct.pack_into('<Q',expected,base+72,table)
                struct.pack_into('<I',expected,base+16,0)
                crc=zlib.crc32(expected[base:base+92])
                struct.pack_into('<I',expected,base+16,crc)
                assert scratch[offset:offset+16896]==expected,n
        edges=[131072,131073,196613,2097152,16777217,(1<<54)-1]
        edges.extend((1<<k)+delta for k in (31,32,33,40,53) for delta in (-1,0,1,33,34))
        rng=random.Random(4308)
        samples=edges+[rng.randrange(131072,(1<<54)) for _ in range(512)]
        for n in samples:valid(n)
        print('PASS both GPT regions and PMBR',len(samples),'capacities including 2^32 and 2^54 - 1 sectors')
        before=bytes(scratch)
        refused=[(k,k) for k in (0,1,131070,(1<<54)-1,1<<54,(1<<64)-1)]
        for n in samples:refused.extend([(n-1,n),(n-1,(n-1)^(1<<32))])
        for measured,signed in refused:assert make(scratch,measured,signed)==0xffffffff
        assert bytes(scratch)==before
        print('PASS',len(refused),'out-of-range and mismatched geometries left the buffer unchanged')
        start=time.perf_counter()
        for i in range(1024):assert make(scratch,131071+i,131071+i)==0
        elapsed=time.perf_counter()-start
        print('HOST 1024 GPT builds including entry-array CRC',round(elapsed,6),'s',round(elapsed*1e6/1024,2),'us/build')

if __name__=='__main__':run(*components())
