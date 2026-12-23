"""Measure direct native component calls with no file I/O or child launch."""
import ctypes as C, mmap, os, time, csv, statistics, sys
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
root=Path(__file__).resolve().parent
spec=spec_from_file_location('c1bench',root.parent/'r20c/bench.py')
c1=module_from_spec(spec);spec.loader.exec_module(c1)
libc=C.CDLL(None,use_errno=True)
libc.mprotect.argtypes=(C.c_void_p,C.c_size_t,C.c_int)
libc.mprotect.restype=C.c_int
def load(path,selectoff):
    data=path.read_bytes()
    code=mmap.mmap(-1,len(data),prot=mmap.PROT_READ|mmap.PROT_WRITE)
    code.write(data);addr=C.addressof(C.c_char.from_buffer(code))
    assert libc.mprotect(addr,len(data),mmap.PROT_READ|mmap.PROT_EXEC)==0
    init=C.CFUNCTYPE(None,C.c_void_p)(addr+0x10bc)
    select=C.CFUNCTYPE(C.c_void_p)(addr+selectoff)
    consume=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_size_t,C.c_void_p)(select())
    return code,init,consume
def main(out):
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    variants={'C2':load(root.parent/'r20c2/stats',0x10d8),'C3-compare':load(root/'attempt1/stats',0x11c9),'C3-32lookup':load(root/'attempt2/stats',0x11c9),'C3':load(root/'stats',0x11c9)}
    with (out/'kernel.csv').open('x') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['fixture','round','position','build','wall_ns','cpu_ns'])
        for fixture,data in c1.fixtures().items():
            if not data:continue
            expected=tuple(map(int,c1.mod.oracle(data)[1].split()))
            buf=C.create_string_buffer(data);ptr=C.addressof(buf)
            names=list(variants);n=len(names)
            orders=[seq[i:]+seq[:i] for seq in (names,names[::-1]) for i in range(n)]*5
            for i,order in enumerate(orders):
                for pos,name in enumerate(order):
                    _,init,consume=variants[name]
                    ctx=(C.c_uint64*4)();p=C.addressof(ctx);init(p)
                    c=time.process_time_ns();t=time.monotonic_ns()
                    status=consume(ptr,len(data),p)
                    wall=time.monotonic_ns()-t;cpu=time.process_time_ns()-c
                    assert status==0 and tuple(ctx[:3])==expected
                    w.writerow([fixture,i,pos,name,wall,cpu])
    rows=list(csv.DictReader((out/'kernel.csv').open()))
    with (out/'kernel-summary.csv').open('x') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['fixture','build','n','median_wall_ms','median_cpu_ms'])
        for key in dict.fromkeys((r['fixture'],r['build']) for r in rows):
            rs=[r for r in rows if (r['fixture'],r['build'])==key]
            w.writerow([*key,len(rs),f"{statistics.median(int(r['wall_ns']) for r in rs)/1e6:.4f}",f"{statistics.median(int(r['cpu_ns']) for r in rs)/1e6:.4f}"])
if __name__=='__main__':main(Path(sys.argv[1]))
