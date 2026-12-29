"""Offline cmap/hmtx/GPOS extraction and per-glyph atlas; no shaped string cache."""
import sys,struct,json,hashlib,unicodedata as ud,tempfile
from pathlib import Path
from fontTools.ttLib import TTFont
from PIL import Image,ImageFont,__version__
H=Path(__file__).resolve().parent;R=H.parent
LATIN=H/'source/NotoSans-Regular.ttf'
PIN='89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d'
START=679
def build(out):
    assert hashlib.sha256(LATIN.read_bytes()).hexdigest()==PIN
    f=TTFont(LATIN);cmap=f.getBestCmap();names=f.getGlyphOrder();ids={g:i for i,g in enumerate(names)}
    assert f['head'].unitsPerEm==1000
    old=(R/'r30co/fixtures/mixed.pzb').read_bytes();_,n,m=struct.unpack_from('<8sII',old)
    bases=dict(struct.iter_unpack('<II',old[16:16+8*n]))
    recipes={struct.unpack_from('<I',old,i)[0]:old[i:i+32] for i in range(16+8*n,len(old),32)}
    # Primary font wins. Fallback: printable ASCII absent in primary,
    # Latin-1/Extended-A letters, and Latin-1 spacing punctuation/symbols.
    cps=[cp for cp in range(0x21,0x180) if cp in cmap and ((cp<=0x7e) or (cp>=0xa0 and (ud.category(chr(cp)).startswith('L') or cp<=0xff and ud.category(chr(cp))[0] in 'PNS'))) and (0x04000000|cp) not in bases]
    glyphs=sorted({cmap[cp] for cp in cps},key=ids.get);gid={g:START+i for i,g in enumerate(glyphs)}
    aliases={}
    for cp in cps:
        g=cmap[cp];advance=f['hmtx'][g][0];assert 0<advance<4096
        k=0x04000000|cp;bases[k]=gid[g]
        for init in (0,1):
            key=gid[g]<<8|init;row=struct.pack('<IHHHhhh',key,1,0,gid[g],advance,0,0)+bytes(16);assert key not in recipes or recipes[key]==row;recipes[key]=row
        nfd=ud.normalize('NFD',chr(cp))
        if len(nfd)==2 and ord(nfd[0]) in cps and 0x300<=ord(nfd[1])<=0x36f:
            a,b=map(ord,nfd);k=0x05000000|(a<<12)|b
            assert k not in bases
            bases[k]=gid[g];aliases[nfd]=cp
    # GPOS lookup 2: first matching subtable, value1.XAdvance only.
    lookup=f['GPOS'].table.LookupList.Lookup[2];assert lookup.LookupType==2 and lookup.LookupFlag==8
    def pair(g,h):
        for t in lookup.SubTable:
            assert (t.ValueFormat1,t.ValueFormat2)==(4,0)
            if g not in t.Coverage.glyphs:continue
            if t.Format==1:
                for r in t.PairSet[t.Coverage.glyphs.index(g)].PairValueRecord:
                    if r.SecondGlyph==h:return r.Value1.XAdvance
            elif t.Format==2:
                return t.Class1Record[t.ClassDef1.classDefs.get(g,0)].Class2Record[t.ClassDef2.classDefs.get(h,0)].Value1.XAdvance
            else:raise AssertionError(t.Format)
        return 0
    values=[pair(g,h) for g in glyphs for h in glyphs]
    for i,a in enumerate(values):assert 0<f['hmtx'][glyphs[i//len(glyphs)]][0]+a<4096
    assert all(-128<=v<=127 for v in values) and len(values)<1<<24
    matrix=b''.join(struct.pack('<I',i|((v&255)<<24)) for i,v in enumerate(values) if v)
    blob=struct.pack('<8sII',b'PZBNG003',len(bases),len(recipes))+b''.join(struct.pack('<II',k,v) for k,v in sorted(bases.items()))+b''.join(recipes[k] for k in sorted(recipes))
    kern_offset=len(blob);blob+=matrix
    # Existing masks retained byte-for-byte; relocate payload offsets to
    # expanded fixed-stride header. Remap fallback glyphs only in temp font.
    oldatlas=(R/'r30co/fixtures/mixed.pzm').read_bytes();_,count,px=struct.unpack_from('<8sII',oldatlas);assert count==START and px==32
    count=START+len(glyphs);header=16+16*count;oldheader=16+16*START
    rows=[]
    for i in range(START):
        off,w,h,bx,by,l=struct.unpack_from('<IHHhhI',oldatlas,16+i*16)
        rows.append((off+header-oldheader if off else 0,w,h,bx,by,l))
    data=bytearray(oldatlas[oldheader:])
    for t in f['cmap'].tables:
        if t.isUnicode() and t.format in (4,12):t.cmap={0xe000+i:g for i,g in enumerate(glyphs)}
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'glyph-index.ttf';f.save(p);face=ImageFont.truetype(str(p),32,layout_engine=ImageFont.Layout.BASIC)
        for i,g in enumerate(glyphs):
            mask,off=face.getmask2(chr(0xe000+i),mode='L',anchor='ls')
            im=Image.frombytes('L',mask.size,bytes(mask));bb=im.getbbox();assert bb,(g,mask.size)
            x,y=off[0]+bb[0],off[1]+bb[1];im=im.crop(bb);w,h=im.size;raw=im.tobytes()
            rows.append((header+len(data),w,h,x,y,len(raw)));data.extend(raw)
    atlas=struct.pack('<8sII',b'PZBMA032',count,32)+b''.join(struct.pack('<IHHhhI',*r) for r in rows)+data
    out.mkdir(parents=True,exist_ok=True);(out/'fallback.pzb').write_bytes(blob);(out/'fallback.pzm').write_bytes(atlas)
    info=dict(font_sha256=PIN,primary_glyph_namespace=START,fallback_scalars=cps,fallback_glyphs=len(glyphs),glyph_map={str(cp):gid[cmap[cp]] for cp in cps},original_font_gid={str(gid[g]):ids[g] for g in glyphs},canonical_pairs=aliases,base_rules=len(bases),recipes=len(recipes),kern_offset=kern_offset,kern_nonzero=sum(x!=0 for x in values),kern_pairs=len(values),shape_bytes=len(blob),shape_sha256=hashlib.sha256(blob).hexdigest(),atlas_bytes=len(atlas),atlas_sha256=hashlib.sha256(atlas).hexdigest(),atlas_glyphs=count,pillow=__version__)
    (out.parent/'font.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
    print({k:v for k,v in info.items() if k not in ('fallback_scalars','glyph_map','original_font_gid','canonical_pairs')})
if __name__=='__main__':build(Path(sys.argv[1]))
