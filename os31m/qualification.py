"""Actual native provisioning/refusal and installed resident lifecycle."""
from pathlib import Path
import sys,gzip,time,contextlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31l'))
import vm_release as v
import provision_oracle as o
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('r31l_qualification',ROOT/'os31l/qualification.py')
q=module_from_spec(spec);spec.loader.exec_module(q)
F=b'PZPROV:FAIL\r\n';OK=b'PZPROV:SUCCESS\r\n';TARGET=b'PZPROV:TARGET\r\n'
def operation(target,success=True,**kw):
    medium=gzip.decompress((HERE/'provision.img.gz').read_bytes())
    start=time.perf_counter()
    with contextlib.closing(v.Guest(target,command=medium,**kw)) as g:
        out=g.until(F,OK,timeout=180)
        assert (OK in out)==success and (F in out)!=success,out[-500:]
        if success:assert TARGET in out
        result=g.shutdown()
        if 'second_target' in kw:assert (g.base/'other.img').read_bytes()==kw['second_target']
    if success:o.assert_completed(target,result)
    else:o.assert_unchanged(target,result)
    print(f'PASS actual native provision {"complete" if success else "refusal"}, SHA256={v.digest(result)}, {time.perf_counter()-start:.3f}s')
    return result
def mutate(raw,index,data):
    b=bytearray(raw);b[index:index+len(data)]=data;return bytes(b)
def run():
    claim=o.claimed_target()
    result=operation(claim)
    assert result==o.canonical()
    print('PASS entire 64 MiB provisioned disk equals independent pinned deploy image')
    q.refuse_boot(result)
    a=q.command(result,1);v.boot(a,1)
    b=q.command(a,2);v.boot(b,2,ram=384)
    c=q.command(b,3);v.boot(c,1)
    for case,disk in (
        ('unclaimed zero disk',bytes(len(claim))),
        ('wrong marker tail',mutate(claim,100001*512-1,b'\x01')),
        ('foreign MBR',mutate(claim,511,b'\x01')),
        ('foreign data at LBA 65539',mutate(claim,65539*512+13,b'\x01')),
        ('foreign final sector',mutate(claim,131071*512+1,b'\x01')),
        ('already provisioned disk',result),
        ('installed disk',a)):
        operation(disk,False);print('PASS refusal',case)
    operation(claim,False,second_target=claim)
    operation(claim,False,read_only=True)
    other=mutate(bytes(len(claim)),123456,b'untouched independent data')
    operation(claim,True,second_target=other)
    print('PASS all actual provisioning and install/update/rollback tests')
if __name__=='__main__':run()
