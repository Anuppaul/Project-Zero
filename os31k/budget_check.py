"""External actual VM lab: authorised app2 PAUSE loop and bounded teardown.

Usage: source vm-lab/env; python3 os31k/budget_check.py
Pass --mode calls for the authorised app2 yield-only loop.
The alternate native image exists only as disposable VM media.
"""
from pathlib import Path
import contextlib
import hashlib
import statistics
import struct
import subprocess
import time
import vm_check as v
import fixture
import layout
import app_schedule_check as sc

HERE=Path(__file__).resolve().parent

def run(repeats=3,mode='budget'):
    assert repeats>=1 and mode in ('budget','calls')
    v.c.EFI,labels=layout.image(app2_mode=mode)
    v.c.IMG=layout.disk(v.c.EFI)
    v.c.READY=v.READY
    print(subprocess.check_output([v.c.QEMU,'-version'],text=True).splitlines()[0])
    print(f'{mode} EFI SHA256',hashlib.sha256(v.c.EFI).hexdigest())
    print(f'{mode} disk SHA256',hashlib.sha256(v.c.IMG).hexdigest())
    pkgs=[(HERE/f'app{i}{"-"+mode if i==2 else ""}.pza').read_bytes() for i in range(3)]
    budget=pkgs[2]
    code=bytes.fromhex('f390ebfc' if mode=='budget' else 'b801000000cd80ebf7')
    assert budget[:32]==struct.pack('<8s6I',b'PZAPP001',1,2,0,len(code),0,0)
    assert budget[32:32+len(code)]==code and not any(budget[32+len(code):])
    records=[(fixture.DIR,0,b'',b'')]+[(fixture.FILE,1,f'app{i}.pza'.encode(),b) for i,b in enumerate(pkgs)]
    disk=fixture.put_snapshot(fixture.make(),0,7,records)
    boot=[]
    for iteration in range(repeats):
        with contextlib.closing(v.Guest(256,False,initial=disk)) as g:
            g.wait()
            boot.append(time.perf_counter()-g.start)
            p,base,sections,*_=v.ready(g)
            services=sc.check(g,p,7,pkgs,variant=mode)
            assert len(services)==8 and all(i!=2 for i,_ in services)
            control=struct.unpack('<8s19Q',g.memory(p+0x373000,160))
            record=struct.unpack('<32Q',g.memory(p+0x374200,256))
            assert control[-1]==1
            if mode=='budget':
                assert record[:8]==(4,p+0x383000,32,32,0,0,0x100,0)
                result='32 actual app2 PIT deliveries'
            else:
                assert record[0:2]==(4,p+0x383000) and record[4:8]==(128,127,0x100,0)
                assert record[2]==record[3]+128 and record[3]<32
                result='128 actual app2 system calls, exactly 127 completed yields'
            # Terminal budget slot shows no SDK activity; both peers succeed.
            svc=g.memory(p+0x38c000,4096)
            assert struct.unpack_from('<8sQ',svc)==(b'PZASVC01',8)
            assert struct.unpack_from('<6QqQ',svc,0x100)==(4,1,0,1,0,2,0,10)
            assert struct.unpack_from('<6QqQ',svc,0x140)==(4,0,1,1,0,2,0,8589934593)
            assert svc[0x180:0x1c0]==bytes(64)
            loader=struct.unpack('<8s7Q',g.memory(p+0x38a000,64))
            assert loader==(b'PZLOAD01',7,3,0,0,3,7,0)
            assert g.memory(p+0x375000,3*0x7000)==bytes(3*0x7000)
            assert g.disk.read_bytes()==disk
            print(f'{mode} boot {iteration+1}: {boot[-1]:.3f}s to resident-ready marker; {result}, terminal RFLAGS={record[27]:#x}, software reason 0x100, two successful peers, all three root/data/code slots scrubbed, PZFS unchanged')
    print(f'PASS all {repeats} {mode} VM runs; whole-boot wall times min/median/max {min(boot):.3f}/{statistics.median(boot):.3f}/{max(boot):.3f}s; timeout budget {"32 PIT deliveries (nominal 320ms worth of PIT ticks, not wall-clock SLA)" if mode=="budget" else "128 system calls"}')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('budget','calls'),default='budget')
    parser.add_argument('--repeats',type=int,default=3)
    opt=parser.parse_args()
    run(repeats=opt.repeats,mode=opt.mode)
