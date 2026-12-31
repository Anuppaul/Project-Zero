"""Interrupt a completed firmware repair by refusing the ATA durability barrier."""
from volatile43 import *

def exercise(path):
    with Service() as s:
        raw,img,l=init(path,1,*packages(),s)
        disk=path/'release.img'
        seed=disk.read_bytes()
        wrong=bytearray(seed)
        wrong[bank_offset(0)+2048]^=1
        disk.write_bytes(wrong)
        with cached(path,raw,fail_flush=True) as (g,primary,mirror):
            deadline=time.monotonic()+75
            while g.log.stat().st_size<32:
                assert time.monotonic()<deadline and b'PZREL:FAIL' not in serial(path)
                time.sleep(.05)
            record=g.log.read_bytes()
            assert b'PZ43:RESTORED' in serial(path)
            assert record[:8]==b'PZFAIL02' and len(record)==32,record
            assert struct.unpack_from('<Q',record,8)[0]==0x8000000000000015
            assert primary.failed==1 and primary.stats()==(abi.BANK,0,abi.BANK)
            assert primary.ram==seed and mirror.writes==0
            cut(g)
        assert disk.read_bytes()==wrong and enroll(str(path/'tpm'))==anchor42(initial(img))
        print('PASS failed ATA flush after firmware readback, stopped before desktop, unchanged archive and TPM')
        with cached(path,raw) as (g,primary,mirror):
            try:boot(g,path,0)
            except Exception:
                print("Stopped",g.log.read_bytes().hex(),primary.stats(),serial(path)[-130:])
                raise
            assert b'PZ43:RESTORED' in serial(path)
            assert primary.stats()==(abi.BANK,1,0) and mirror.writes==0
            cut(g)
        assert disk.read_bytes()==seed and enroll(str(path/'tpm'))==anchor42(initial(img))
        print('PASS fresh boot retried and persisted the identical OS')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td,profile():exercise(Path(td))
