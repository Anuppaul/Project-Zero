"""Exercise valid old disk pairs against an unchanged, newer software TPM."""
from secure43 import *

def exercise(path):
    with Service() as s:
        mod,ps=packages()
        raw,img,l=init(path,1,mod,ps,s)
        disk,copy=[path/name for name in ('release.img','rescue.img')]
        a0,b0=disk.read_bytes(),copy.read_bytes()
        state=str(path/'tpm')
        with patch.object(m,'attach',lambda _:contextlib.nullcontext()),vm(path,1,raw) as g:
            denied(g,path)
            assert b'PZREL:TARGET' in serial(path) and b'PZ43:REPAIR' not in serial(path)
        assert disk.read_bytes()==a0 and copy.read_bytes()==b0
        print('PASS no TPM, no writes, no desktop')
        with vm(path,1,raw) as g:
            x=Build(g,*boot(g,path,0),ps,s)
            x.key('down')
            slot=x.preview42(initial(img),l,0x5601)
            x.publish()
            boot(g,path,1)
        a1,b1=disk.read_bytes(),copy.read_bytes()
        assert bank(a1,1)==bank(b1,1)==slot and enroll(state)==anchor42(slot)
        disk.write_bytes(a0)
        copy.write_bytes(b0)
        with vm(path,1,raw) as g:
            denied(g,path)
            assert b'PZ43:REPAIR' not in serial(path)
        assert disk.read_bytes()==a0 and copy.read_bytes()==b0 and enroll(state)==anchor42(slot)
        print('PASS replay of both complete seed disks rejected against generation 1')
        copy.write_bytes(b1)
        with vm(path,1,raw) as g:
            x=Build(g,*boot(g,path,0,1),ps,s)
            assert b'PZ43:RESTORED' in serial(path)
            assert counters(g,'release')==(abi.BANK,12,1,0) and not counters(g,'rescue')[0]
            x.shortcut(1);x.frame();x.stop()
        assert disk.read_bytes()==a1 and copy.read_bytes()==b1
        assert enroll(state)==anchor42(slot) and m.nv(state)==Oracle(raw).digest()
        print('PASS current archive alone restored committed generation 1 and launched Goals')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td,profile():exercise(Path(td))
