"""Offline font *data* preparation only. No delivered runtime uses Pillow or FreeType."""
import hashlib,struct,sys
from pathlib import Path
from PIL import Image,ImageFont
from fontTools.ttLib import TTFont
PIN="54bf827eb99404e8f430c330ad30f063334f637eba0109b6a18d4f566a8e9dd8"
W,H,ADV=12,20,12
def pack(font_path):
    p=Path(font_path);assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN
    font=ImageFont.truetype(str(p),16);tab=TTFont(p).getBestCmap()
    keys=sorted(set(range(0x20,0x7f))|set(range(0xa0,0x100))|set(range(0x391,0x3ca))|set(range(0x410,0x450))|{0x2013,0x2014,0x2022,0x20ac,0xfffd})
    keys=[k for k in keys if k in tab]
    masks=[]
    from PIL import ImageDraw
    for k in keys:
        im=Image.new("L",(W,H));ImageDraw.Draw(im).text((1,15),chr(k),font=font,fill=255,anchor="ls");masks.append(im.tobytes())
    return struct.pack("<8s4I",b"PZFNT001",len(keys),W,H,ADV)+struct.pack("<"+"I"*len(keys),*keys)+b"".join(masks)
if __name__=="__main__":Path(sys.argv[2]).write_bytes(pack(sys.argv[1]))
