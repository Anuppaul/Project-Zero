"""External byte packing for native direct-literal IDs 298–300; old IDs unchanged."""
from pathlib import Path
import sys, struct, hashlib
import freetype
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'r24a'),str(ROOT/'r30cp'),str(ROOT/'r30q')]
from byte_layout import Image,imm
from font_asset import LATIN,PIN
from build import records

def shape(old):
    a=Image();a.b.extend(old);h,L,j=a.h,a.label,a.rel
    a.labels.update(resume=0xea4,done=0x113a,unsupported=0x111b)
    assert a.b[0xe9e:0xea4]==bytes.fromhex('8b042483f820')
    a.b[0xe9e:0xea4]=bytes.fromhex('e90000000090');a.fixes.append((0xe9f,'bullet'))
    L('bullet');h('8b0424 3d22200000');j('0f85','original')
    h('837c244401');j('0f85','unsupported')
    h('4885db');j('0f84','result')
    h('41c707bb030000 41c7470478010000 49c7470800000000')
    L('result');h('b801000000');j('e9','done')
    L('original');h('83f820');j('e9','resume')
    return a.finish()

def atlas(old):
    assert hashlib.sha256(LATIN.read_bytes()).hexdigest()==PIN
    assert struct.unpack_from('<8sII',old)==(b'PZBMA032',955,32)
    face=freetype.Face(str(LATIN));face.set_pixel_sizes(0,32)
    assert face.get_char_index(0x2022)==526
    face.load_glyph(526,freetype.FT_LOAD_RENDER)
    g=face.glyph;b=g.bitmap;raw=bytes(b.buffer)
    marks=[divmod(i,b.pitch) for i,v in enumerate(raw) if v]
    rows,cols=zip(*marks);l,t,r,d=min(cols),min(rows),max(cols)+1,max(rows)+1
    coverage=b''.join(raw[k*b.pitch+l:k*b.pitch+r] for k in range(t,d))
    header=bytearray(struct.pack('<8sII',b'PZBMA032',956,32))
    for off,w,h,bx,by,n in struct.iter_unpack('<IHHhhI',old[16:15296]):
        header+=struct.pack('<IHHhhI',off+16 if off else 0,w,h,bx,by,n)
    header+=struct.pack('<IHHhhI',len(old)+16,r-l,d-t,g.bitmap_left+l,t-g.bitmap_top,len(coverage))
    assert len(header)==15312
    return bytes(header)+old[15296:]+coverage

def raster(old,size):
    out=old
    for ant,new,n in [(447073,size,3),(955,956,2),(15296,15312,1)]:
        key=struct.pack('<I',ant)
        assert out.count(key)==n,(ant,out.count(key))
        out=out.replace(key,struct.pack('<I',new))
    return out

def main():
    directory=Path(__file__).resolve().parent
    old={k:v[2] for k,v in records((ROOT/'r30u/expanded.pzc').read_bytes()).items()}
    mask=atlas(old[291])
    outputs={298:shape(old[290]),299:mask,300:raster(old[292],len(mask))}
    for k,v in outputs.items():
        (directory/f'{k}.bin').write_bytes(v);print(k,len(v),hashlib.sha256(v).hexdigest())
    print('bullet',struct.unpack_from('<IHHhhI',mask,16+955*16))
if __name__=='__main__':main()
