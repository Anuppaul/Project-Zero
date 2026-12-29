"""External Unicode/font table packing, never part of runtime."""
import gzip,struct
from pathlib import Path
from fontTools.ttLib import TTFont
H=Path(__file__).resolve().parent
TYPES='URLDCT' # U=0 R=1 L=2 D=3 C=4 T=5
FONT=H/'source/NotoNaskhArabic-Regular.ttf'
def joining():
    p=bytearray(0x110000)
    for row in gzip.decompress((H/'source/DerivedJoiningType.txt.gz').read_bytes()).decode().splitlines():
        row=row.split('#')[0].strip()
        if not row:continue
        span,t=map(str.strip,row.split(';'));a=span.split('..');lo,hi=int(a[0],16),int(a[-1],16)
        p[lo:hi+1]=bytes([TYPES.index(t)])*(hi-lo+1)
    return b''.join(struct.pack('<II',i,v) for i,v in enumerate(p) if i==0 or v!=p[i-1])
def font_tables():
    f=TTFont(FONT);g=f['GSUB'].table;glyphs=f.getGlyphOrder();ids={v:i for i,v in enumerate(glyphs)}
    arab=next(r.Script.DefaultLangSys for r in g.ScriptList.ScriptRecord if r.ScriptTag=='arab')
    features={g.FeatureList.FeatureRecord[i].FeatureTag:g.FeatureList.FeatureRecord[i].Feature.LookupListIndex for i in arab.FeatureIndex}
    maps=[]
    for tag in ('fina','init','medi'):
        ix=features[tag];assert len(ix)==1
        lookup=g.LookupList.Lookup[ix[0]];assert lookup.LookupType==1 and lookup.LookupFlag==0
        m={}
        for s in lookup.SubTable:
            for k,v in s.mapping.items():assert k not in m;m[k]=v
        maps.append(m)
    records=b''.join(struct.pack('<I4H',cp,ids[name],*(ids[m.get(name,name)] for m in maps)) for cp,name in sorted(f.getBestCmap().items()))
    advances=b''.join(struct.pack('<H',f['hmtx'].metrics[name][0]) for name in glyphs)
    return records,advances
def anchors():
    f=TTFont(FONT);g=f['GPOS'].table;ids={v:i for i,v in enumerate(f.getGlyphOrder())}
    lookup=g.LookupList.Lookup[0];assert lookup.LookupType==4 and lookup.LookupFlag==0 and len(lookup.SubTable)==1
    s=lookup.SubTable[0];assert s.ClassCount==5 and s.Format==1
    marks=[(65535,0,0)]*len(ids);bases=[(-32768,-32768)*5 for _ in ids]
    for name,r in zip(s.MarkCoverage.glyphs,s.MarkArray.MarkRecord):
        a=r.MarkAnchor;assert a.Format==1;marks[ids[name]]=(r.Class,a.XCoordinate,a.YCoordinate)
    for name,r in zip(s.BaseCoverage.glyphs,s.BaseArray.BaseRecord):
        a=r.BaseAnchor;assert all(v is None or v.Format==1 for v in a)
        bases[ids[name]]=tuple(x for v in a for x in ((-32768,-32768) if v is None else (v.XCoordinate,v.YCoordinate)))
    return b''.join(struct.pack('<HhhH',c,x,y,0) for c,x,y in marks),b''.join(struct.pack('<10h',*r) for r in bases)
