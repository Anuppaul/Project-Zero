"""External literal-byte patch for ID301, 2KiB Unicode default map."""
from pathlib import Path
import struct,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30q'))
from build import records
def body(raw):
    b=bytearray(raw)
    def patch(offset,old,new):
        assert b[offset:offset+len(old)]==old
        assert len(old)==len(new)
        b[offset:offset+len(old)]=new
    def u32(off,old,new):patch(off,struct.pack('<I',old),struct.pack('<I',new))
    u32(3,0x400,0x800);u32(0x50,0x401,0x801)
    u32(0xc8,0xb000,0x13000);u32(0xea7,0xb000,0x13000)
    u32(0xf9,0x1600,0x2600)
    u32(0x313,0x6000,0xa000);u32(0x386,0x6000,0xa000)
    return bytes(b)
if __name__=='__main__':
    r=records((ROOT/'r30v/expanded.pzc').read_bytes())
    Path(__file__).with_name('301.bin').write_bytes(body(r[167][2]))
