"""External lab only. Use the unchanged E fixture with the F spare."""
import native43f as code
import lab43e as prior
from lab43e import lab,platform,Path,tempfile,events,patch,sha,contextlib,time
import zlib,struct

@contextlib.contextmanager
def fixture(path,alternate=False):
    with patch.object(prior,'code',code),prior.fixture(path,alternate=alternate) as m:
        yield m

def check_gpt(raw):
    assert len(raw)==67108864
    assert raw[510:512]==b'\x55\xaa' and raw[450]==238
    assert struct.unpack_from('<II',raw,454)==(1,131071)
    for here,other,table in [(1,131071,2),(131071,1,131039)]:
        h=bytearray(raw[here*512:here*512+92])
        assert h[:8]==b'EFI PART' and struct.unpack_from('<II',h,8)==(65536,92)
        assert struct.unpack_from('<4Q',h,24)==(here,other,34,131038)
        assert struct.unpack_from('<QII',h,72)==(table,128,128)
        checksum=struct.unpack_from('<I',h,16)[0]
        h[16:20]=bytes(4)
        assert zlib.crc32(h)==checksum
        entries=raw[table*512:table*512+16384]
        assert zlib.crc32(entries)==struct.unpack_from('<I',h,88)[0]
        assert struct.unpack_from('<QQ',entries,32)==(2048,99999)
        assert struct.unpack_from('<QQ',entries,160)==(100000,112303)
        assert not any(entries[256:])
    assert raw[1024:17408]==raw[-16896:-512]

def erase(data,parts):
    for name,lba,n,_ in code.PLAN:
        if name in parts:data[lba*512:(lba+n)*512]=bytes(n*512)
    return data

ALL=tuple(s[0] for s in code.PLAN)

def receipts(m):
    return [s[6:].decode() for s in lab.serial(m.path).splitlines() if s.startswith(b'PZ43F:')]

def boot(m,parts=(),esp=(),bank=False,firmware=0):
    total=sum(n*512 for name,_,n,_ in code.PLAN if name in parts)
    total+=sum(n*512 for name,_,n in m.spans if name in esp)+bank*lab.abi.BANK+firmware
    try:frame=m.boot(True,total,events(*esp))
    finally:print('SERIAL',lab.serial(m.path).split(b'PZREL:BEGIN:')[-1][:500],flush=True)
    seq=receipts(m)
    assert seq==['CHECKED',*[n.upper() for n in parts],'VERIFIED'],seq
    check_gpt(m.disk.read_bytes())
    print('PASS GPT',seq,'native bytes',total-firmware,'firmware bytes',firmware,flush=True)
    return frame
