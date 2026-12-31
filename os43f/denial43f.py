"""Conflicting metadata and trust probes with the bank and EFI file erased."""
from lab43f import fixture,platform,lab,Path,tempfile,patch,sha,erase,ALL,receipts,boot,struct,zlib
import denial43e
from secure43 import denied

def conflict(disk):
    # CRC-valid changed header, including a zeroed GUID byte that an
    # erasure-only comparison would allow. Both sides agree on the change.
    for lba in (1,131071):
        off=lba*512
        i=next(i for i in range(off+56,off+72) if disk[i])
        disk[i]=0
        disk[off+16:off+20]=bytes(4)
        struct.pack_into('<I',disk,off+16,zlib.crc32(disk[off:off+92]))

def test(m):
    initial=bytearray(m.damage('file',True))
    # No automatic firmware repair with PMBR absent.
    initial[:512]=bytes(512)
    for name in ['conflict','geometry','partition','mbr','name','pin']:
        data=bytearray(initial)
        if name=='conflict':conflict(data)
        if name=='geometry':data[512+40]^=1
        if name=='partition':data[131039*512+256]=1
        if name=='mbr':data[450]=7
        if name=='name':data[1024+56]^=3
        if name=='pin':
            erase(data,ALL)
            (m.path/'spare.img').rename(m.path/'original.img')
            (m.path/'alternate.img').rename(m.path/'spare.img')
        m.disk.write_bytes(data)
        before=sha((m.path/'spare.img').read_bytes())
        with m.attach(),lab.vm(m.path,1,m.raw,secure=True) as g:
            denied(g,m.path)
            log=lab.serial(m.path)
            assert b'PZ43:SECURE' in log and b'PZ43E:SOURCE' in log
            assert receipts(m)==(['CHECKED'] if name=='pin' else []),log[-300:]
            assert b'PZ43:REPAIR' not in log and b'PZREL:SUCCESS' not in log
            assert not lab.counters(g,'spare')[0]
        assert sha((m.path/'spare.img').read_bytes())==before
        if name=='pin':
            (m.path/'spare.img').rename(m.path/'alternate.img')
            (m.path/'original.img').rename(m.path/'spare.img')
        m.audit(data)
        print('DENIED',name,'no writes or launch',flush=True)
    boot(m,ALL,('file',),True)
    print('PASS matched spare restored same damaged device',flush=True)
    # Replay all nine inherited E controls, this time with the MBR erased.
    original=m.damage
    def damage(kind,bank):
        data=bytearray(original(kind,bank))
        data[:512]=bytes(512)
        m.disk.write_bytes(data)
        return bytes(data)
    with patch.object(m,'damage',damage):denial43e.exercise(m)

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),alternate=True) as m:test(m)
