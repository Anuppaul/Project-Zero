"""Test-only fault variants, provisioned as such before the first boot."""
import tempfile,struct
from pathlib import Path
from unittest.mock import patch
from lab43c import lab,code,fixture
from retry43c import Flush,cached,cut

def faulty(name):
    def seed(*args):
        data,l=code.image(*args)
        # Modify only the expected base or the mask on samples. All
        # decisions and error exits are from the ordinary guest driver.
        before,after={
            'wrong-base':('25feffffff 3d00b00000','25feffffff 3d00b10000'),
            'frozen':('66ba08b0 ed 25ffffff00','66ba08b0 ed 2500000000')
        }[name]
        off=l['disk42_probe']-3072
        end=l['copy43_probe']-3072
        page=data[off:end]
        assert page.count(bytes.fromhex(before))==(1 if name=='wrong-base' else 2)
        page=page.replace(bytes.fromhex(before),bytes.fromhex(after))
        return data[:off]+page+data[end:],l
    return seed

def test(path,name):
    with lab.Service() as srv,patch.object(lab.native,'image',faulty(name)):
        raw,img,l=lab.init(path,1,*lab.packages(),srv)
        disk=path/'release.img'
        seed=disk.read_bytes()
        archive=(path/'rescue.img').read_bytes()
        damaged=bytearray(seed)
        damaged[lab.bank_offset(0)+2048]^=1
        disk.write_bytes(damaged)
        hold=Flush(disk,None)
        with cached(path,raw) as (g,primary,mirror):
            primary.file=hold
            try:
                rec=g.wait()
                magic,error,_,p=struct.unpack('<8sQQQ',rec)
                print('CLOCK',name,rec.hex(),primary.stats(),flush=True)
                assert magic==b'PZFAIL02' and error==0x8000000000000015
                assert b'PZ43:RESTORED' in lab.serial(path)
                diag=struct.unpack('<4sIQ6I',g.memory(p+code.DIAG,40))
                tag,role,ret,status,mask,ticks,wraps,reason,port=diag
                assert tag==b'ATAC' and role==mask==ticks==wraps==0
                if name=='wrong-base':
                    assert not hold.started.is_set() and reason==1 and not (port or status or ret)
                else:
                    assert hold.started.is_set() and reason==4 and status&128 and port==0xb008
                    assert l['disk42_complete']<ret-p+l['report']<l['disk42_ok']
                assert primary.stats()==(lab.abi.BANK,0,lab.abi.BANK)
                assert mirror.ram==archive and primary.ram==seed
                cut(g)
            finally:hold.drop.set()
        state=str(path/'tpm')
        assert disk.read_bytes()==damaged and (path/'rescue.img').read_bytes()==archive
        assert lab.enroll(state)==lab.anchor42(lab.initial(img)) and lab.m.nv(state)==lab.Oracle(raw).digest()
        print('PASS synthetic',name,'reason',reason,'no release or TPM change',flush=True)

if __name__=='__main__':
    for name in ('wrong-base','frozen'):
        with fixture(),tempfile.TemporaryDirectory() as td,lab.profile():
            test(Path(td),name)
