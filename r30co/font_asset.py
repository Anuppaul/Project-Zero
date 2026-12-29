"""Offline extension of the pinned font's cmap/hmtx and glyph atlas.
HarfBuzz is used only for external qualification, not as a data source."""
import sys,struct,json,hashlib,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r30cc'))
from font_data import Font,FONT
from hb_oracle import Oracle
from atlas import pack
def build(out):
    f=Font();o=Oracle(FONT)
    old=(R/'r30cc/fixtures/bengali.pzb').read_bytes()
    _,n,m=struct.unpack_from('<8sII',old)
    bases=dict(struct.iter_unpack('<II',old[16:16+n*8]))
    recipes={struct.unpack_from('<I',old,i)[0]:old[i:i+32] for i in range(16+n*8,len(old),32)}
    assert len(bases)==n and len(recipes)==m
    cps=[]
    for cp,g in sorted(f.cmap.items()):
        if unicodedata.category(chr(cp))[0] not in 'PNSZ':continue
        if cp in (32,0x964,0x965) or 0x9e6<=cp<=0x9ef:continue
        # All remaining spacing punctuation/numerals/symbols present in font.
        k=(1<<24)+(cp-0x980) if 0x980<=cp<0xa00 else (4<<24)+cp
        assert k not in bases
        gid=f.ids[g];advance=f.metrics[g][0];assert gid and advance>0
        assert o.run(chr(cp))==[(gid,advance,0,0)]
        bases[k]=gid;cps.append(cp)
        for init in (0,1):
            key=(gid<<8)|init
            row=struct.pack('<IHHHhhh',key,1,0,gid,advance,0,0)+bytes(16)
            assert key not in recipes or recipes[key]==row
            recipes[key]=row
    blob=struct.pack('<8sII',b'PZBNG002',len(bases),len(recipes))+b''.join(struct.pack('<II',k,v) for k,v in sorted(bases.items()))+b''.join(recipes[k] for k in sorted(recipes))
    atlas,ainfo=pack(blob)
    out.mkdir(parents=True,exist_ok=True)
    (out/'mixed.pzb').write_bytes(blob);(out/'mixed.pzm').write_bytes(atlas)
    info=dict(added_scalars=cps,added_count=len(cps),base_rules=len(bases),recipes=len(recipes),shape_bytes=len(blob),shape_sha256=hashlib.sha256(blob).hexdigest(),atlas=ainfo)
    (out.parent/'font.json').write_text(json.dumps(info,indent=2)+'\n');print(info)
    o.close()
if __name__=='__main__':build(Path(sys.argv[1]))
