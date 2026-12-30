"""External VM target discovery refusal oracle (no valuable disks involved)."""
import contextlib,gzip,time
from pathlib import Path
import vm_release as vm
HERE=Path(__file__).resolve().parent
S=512;MARKER=100000*S
BEGIN=b'PZREL:BEGIN:1\r\n';FAIL=b'PZREL:FAIL\r\n';TARGET=b'PZREL:TARGET\r\n'
def run():
    vm.v.initialize()
    target=gzip.decompress((HERE/'deployment.img.gz').read_bytes())
    cmd=gzip.decompress((HERE/'install.img.gz').read_bytes())
    cases=[]
    b=bytearray(target);b[MARKER:MARKER+512]=bytes(512);cases.append(('absent identity',bytes(b),{}))
    b=bytearray(target);b[MARKER+511]=1;cases.append(('noncanonical identity tail',bytes(b),{}))
    b=bytearray(target);b[MARKER+8]^=1;cases.append(('wrong identity geometry',bytes(b),{}))
    cases.append(('multiple exact identity disks',target,{'second_target':target}))
    for name,disk,kw in cases:
        t=time.perf_counter()
        with contextlib.closing(vm.Guest(disk,cmd,**kw)) as g:
            out=g.until(FAIL,timeout=30)
            assert BEGIN in out and TARGET not in out and b'PZREL:SUCCESS' not in out,out
            assert g.shutdown()==disk
            if kw:assert (g.base/'other.img').read_bytes()==target
        print(f'PASS actual UEFI refusal: {name}, every attached disk byte unchanged, {time.perf_counter()-t:.3f}s')
if __name__=='__main__':run()
