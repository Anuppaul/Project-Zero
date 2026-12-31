"""Destructive experiments on temporary copies and independent cold boot."""
from lab43f import platform,lab,Path,tempfile,fixture,erase,ALL,boot,check_gpt

def test(m):
    check_gpt(m.original)
    # Unmanaged space and inactive bank canaries.
    base=bytearray(m.original)
    for lba in [34,2047,50000,lab.bank_offset(1)//512+8,131038]:
        base[lba*512:(lba+1)*512]=bytes(range(256))*2
    m.original=bytes(base)
    blank=bytearray(m.damage('blank',True))
    blank[50000*512:50001*512]=base[50000*512:50001*512]
    m.disk.write_bytes(erase(blank,ALL))
    frame=boot(m,ALL,tuple(x[0] for x in m.spans),True)
    assert m.boot(False,0,[],True,False)==frame
    print('PASS independent boot with both recovery devices detached and all five canaries',flush=True)
    assert boot(m)==frame
    for parts in [('rear_header','front_header'),('front_table','front_header','pmbr'),
                  ('rear_table','rear_header','pmbr'),('pmbr',),('rear_table','front_table')]:
        m.disk.write_bytes(erase(bytearray(base),parts))
        assert boot(m,parts)==frame
    for lba in (1,131071):
        damaged=bytearray(base)
        damaged[lba*512+16]^=0x40
        m.disk.write_bytes(damaged)
        assert boot(m,firmware=16896)==frame
    print('PASS recovered both sides, firmware-only controls and clean spare',flush=True)

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
