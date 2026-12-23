"""External paired consumer-only timing over 16 KiB chunks; no instruction generation."""
import csv, ctypes as C, mmap, struct, sys, time
from pathlib import Path
from bench import fixtures,mod,root
libc=C.CDLL(None,use_errno=True)
libc.mprotect.argtypes=(C.c_void_p,C.c_size_t,C.c_int)
libc.mprotect.restype=C.c_int
def component(exe):
    data=exe.read_bytes()
    assert data[0x10bc:0x10c3]==bytes.fromhex('48c70700000000')
    assert data[0x10d8:0x10db]==bytes.fromhex('480132')
    code=mmap.mmap(-1,len(data),prot=mmap.PROT_READ|mmap.PROT_WRITE)
    code.write(data);addr=C.addressof(C.c_char.from_buffer(code))
    assert libc.mprotect(addr,len(data),mmap.PROT_READ|mmap.PROT_EXEC)==0
    return code,C.CFUNCTYPE(None,C.c_void_p)(addr+0x10bc),C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_size_t,C.c_void_p)(addr+0x10d8)
def main(out):
    builds={'R20-B':component(root.parent/'r20b/stats'),'R20-C1':component(root/'stats')}
    with out.open('x') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['fixture','round','position','build','wall_ns','process_cpu_ns'])
        for name,data in fixtures().items():
            if not data:continue
            buf=C.create_string_buffer(data);base=C.addressof(buf)
            chunks=[(base+i,min(len(data)-i,16384)) for i in range(0,len(data),16384)]
            expected=tuple(map(int,mod.oracle(data)[1].split()))
            for i in range(12):
                for pos,b in enumerate(list(builds)[::1 if i%2==0 else -1]):
                    _,init,consume=builds[b];ctx=(C.c_uint64*4)();p=C.addressof(ctx);init(p)
                    t=time.monotonic_ns();cpu=time.process_time_ns()
                    for ptr,length in chunks:
                        assert consume(ptr,length,p)==0
                    used=time.process_time_ns()-cpu;elapsed=time.monotonic_ns()-t
                    assert struct.unpack_from('<QQQ',ctx)==expected
                    w.writerow([name,i,pos,b,elapsed,used])
            print(name,'24 verified component timings',flush=True)
if __name__=='__main__':main(Path(sys.argv[1]))
