"""Offline font raster asset. Native runtime uses only read-only coverage masks."""
import struct,sys,tempfile,hashlib,json
from pathlib import Path
from PIL import Image,ImageFont,__version__
from font_data import Font,FONT
def pack(shape):
    f=Font();b=shape;_,n,r=struct.unpack_from("<8sII",b);used=set()
    for i in range(r):
        p=16+8*n+32*i;_,c,_=struct.unpack_from("<IHH",b,p)
        for j in range(c):used.add(struct.unpack_from("<H",b,p+8+j*8)[0])
    # Remap glyph IDs to private-use scalars in an ephemeral font only.
    for t in f.f["cmap"].tables:
        if t.isUnicode() and t.format in (4,12):t.cmap={0xe000+i:g for i,g in enumerate(f.names)}
    rows=[];masks=bytearray();header=16+16*len(f.names)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"glyph-index.ttf";f.f.save(p)
        face=ImageFont.truetype(str(p),32,layout_engine=ImageFont.Layout.BASIC)
        for i in range(len(f.names)):
            if i not in used:rows.append((0,0,0,0,0,0));continue
            m,off=face.getmask2(chr(0xe000+i),mode="L",anchor="ls");w,h=m.size
            if not w or not h:rows.append((header+len(masks),0,0,0,0,0));continue
            im=Image.frombytes("L",(w,h),bytes(m));bb=im.getbbox()
            if bb is None:rows.append((header+len(masks),0,0,0,0,0));continue
            x,y=off[0]+bb[0],off[1]+bb[1];im=im.crop(bb);w,h=im.size;raw=im.tobytes()
            rows.append((header+len(masks),w,h,x,y,len(raw)));masks.extend(raw)
    data=struct.pack("<8sII",b"PZBMA032",len(rows),32)+b"".join(struct.pack("<IHHhhI",*r) for r in rows)+masks
    return data,{"pillow":__version__,"glyphs_used":len(used),"glyphs_with_masks":sum(r[-1]>0 for r in rows),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
if __name__=="__main__":
    out=Path(sys.argv[1]);data,info=pack((out/"bengali.pzb").read_bytes());(out/"bengali.pzm").write_bytes(data);(out.parent/"atlas-evidence.json").write_text(json.dumps(info,indent=2)+"\n");print(info)
