"""Offline OpenType data packing. Runtime shaping consumes only immutable tables."""
import sys,struct,tempfile
from pathlib import Path
from PIL import Image, ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30cc'))
from font_data import Font, SUFFIXES, suffix_id

def bases(f,blob):
    _,n,m=struct.unpack_from('<8sII',blob)
    assert (n,m)==(879,11458)
    cons={cp for cp in f.cmap if 0x995<=cp<=0x9b9 or cp in (0x9dc,0x9dd,0x9df,0x9f0,0x9f1)}
    for key,gid in struct.iter_unpack('<II',blob[16:16+n*8]):
        tag=key>>24
        if tag not in (1,2,3) or tag==1 and key&255>=128:continue
        cps=[0x980+((key>>(7*i))&127) for i in range(tag)]
        if all(c in cons for c in cps):
            yield '্'.join(map(chr,cps)),gid

class Context(Font):
    # Extend R30-CC's selected GSUB and GPOS lookups for reph and split glyphs.
    def shape_recipe(self,base,suffix,initial,reph,nasal=False):
        if suffix in ("ো","ৌ"):
            g=[self.cmap[0x9c7],base,self.cmap[0x9be if suffix=="ো" else 0x9d7]]
        elif suffix in ("ি","ে","ৈ"):g=[self.cmap[ord(suffix)],base]
        else:g=[base]+[self.cmap[ord(c)] for c in suffix]
        if reph:
            if suffix in ("ো","ৌ"):g.insert(2,"rephbeng")
            elif suffix in ("ি","ে","ৈ","ু","ূ","ৃ","ৄ","্","ৢ","ৣ"):g.append("rephbeng")
            else:g.insert(1,"rephbeng")
        if nasal:
            if reph and suffix!="ী":g.insert(g.index("rephbeng"),self.names[5])
            elif suffix in ("া","ো"):g.insert(-1,self.names[5])
            else:g.append(self.names[5])
        if initial and g[0] in self.gs[13].SubTable[0].mapping:g[0]=self.gs[13].SubTable[0].mapping[g[0]]
        # Ordered supported GSUB features for the small grammar.
        for i in (18,21,23,25,27,28,30,35,37,38,39,39,43,49,52):
            if self.gs[i].LookupType==4:g=self.lig(g,(i,))
            else:g=self.context(g,i)
        assert 1<=len(g)<=7
        pos=[[self.ids[x],self.metrics[x][0],0,0] for x in g]
        # GPOS mark advances are zero after shaping.
        for i,x in enumerate(g):
            if self.classes.get(x)==3:pos[i][1]=0
        for li in (0,1):
            l=self.gp[li];s=l.SubTable[0]
            for i,x in enumerate(g[:-1]):
                if x not in s.Coverage.glyphs:continue
                j=i+1
                if l.LookupFlag&8:
                    while j<len(g) and self.classes.get(g[j])==3:j+=1
                if j==len(g):continue
                y=g[j];v=None
                if s.Format==1:
                    for r in s.PairSet[s.Coverage.glyphs.index(x)].PairValueRecord:
                        if r.SecondGlyph==y:v=r.Value1;break
                else:v=s.Class1Record[s.ClassDef1.classDefs.get(x,0)].Class2Record[s.ClassDef2.classDefs.get(y,0)].Value1
                if v:pos[i][1]+=getattr(v,"XAdvance",0) or 0
        for li in (2,3,4):
            s=self.gp[li].SubTable[0]
            for i,x in enumerate(g):
                if x not in s.MarkCoverage.glyphs:continue
                j=i-1
                while j>=0 and self.classes.get(g[j])==3:j-=1
                if j<0 or g[j] not in s.BaseCoverage.glyphs:continue
                m=s.MarkArray.MarkRecord[s.MarkCoverage.glyphs.index(x)];b=s.BaseArray.BaseRecord[s.BaseCoverage.glyphs.index(g[j])].BaseAnchor[m.Class]
                if b:
                    pos[i][2]=pos[j][2]+b.XCoordinate-m.MarkAnchor.XCoordinate-sum(p[1] for p in pos[j:i])
                    pos[i][3]=pos[j][3]+b.YCoordinate-m.MarkAnchor.YCoordinate
        # Lookup 5 dispatches 6 for a vocalic mark following a class-1 base.
        rule,adj=(self.gp[i].SubTable[0] for i in (5,6))
        for i,x in enumerate(g[1:],1):
            if x in adj.Coverage.glyphs and rule.BacktrackClassDef.classDefs.get(g[i-1])==1:
                pos[i][2]+=adj.Value[adj.Coverage.glyphs.index(x)].XPlacement
        return [tuple(p) for p in pos]

def masks(f,old,used):
    data=bytearray(old)
    missing=sorted(g for g in used if not struct.unpack_from('<I',old,16+g*16)[0])
    assert len(missing)==30
    for t in f.f['cmap'].tables:
        if t.isUnicode() and t.format in (4,12):
            t.cmap={0xe000+i:g for i,g in enumerate(f.names)}
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'index.ttf'
        f.f.save(path)
        face=ImageFont.truetype(str(path),32,layout_engine=ImageFont.Layout.BASIC)
        for i in missing:
            mask,off=face.getmask2(chr(0xe000+i),mode='L',anchor='ls')
            im=Image.frombytes('L',mask.size,bytes(mask))
            bb=im.getbbox()
            if not bb:
                assert i==524
                struct.pack_into('<I',data,16+i*16,len(data))
                continue
            ink=im.crop(bb)
            struct.pack_into('<IHHhhI',data,16+i*16,len(data),*ink.size,
                             off[0]+bb[0],off[1]+bb[1],len(ink.tobytes()))
            data.extend(ink.tobytes())
    return bytes(data)

def tables(blob,old):
    f=Context()
    roots=list(bases(f,blob))
    assert len(roots)==349
    saved={}
    for p in range(7048,7048+11458*32,32):
        k,n,_=struct.unpack_from('<IHH',blob,p)
        saved[k]=list(struct.iter_unpack('<Hhhh',blob[p+8:p+8+n*8]))
    # Two context columns are required only for E, AI, O and AU.
    columns=bytearray([255])*256
    width=0
    for suffix in SUFFIXES:
        col=suffix_id(suffix)*2
        columns[col]=width
        width+=1
        if suffix in ("ে","ৈ","ো","ৌ"):width+=1
        columns[col+1]=width-1
    assert width==23
    directory=[65535]*(4*955)
    offsets=[]
    palette,seen={},{}
    vectors=bytearray()
    vowels={f.ids[f.cmap[i]] for i in range(0x985,0x995) if i in f.cmap}
    for gid in sorted({gid for _,gid in roots}|vowels):
        for mode in range(4):
            if gid in vowels and mode&1:continue
            cells=[65535]*width
            for suf in SUFFIXES:
                if mode>=2 and (not suf or suf not in "ািীুূৃৄেৈোৌৢৣ"):continue
                for init in (0,1):
                    seq=f.shape_recipe(f.names[gid],suf,init,mode&1,mode>=2)
                    ix=suffix_id(suf)*2+init
                    if mode==0 and (gid<<8|ix) in saved:
                        assert saved[gid<<8|ix]==seq
                        continue
                    ids=tuple(palette.setdefault(p,len(palette)) for p in seq)
                    if ids not in seen:
                        seen[ids]=len(vectors)//2
                        vectors.extend(struct.pack('<'+'H'*len(ids),*ids[:-1],ids[-1]|32768))
                    assert cells[columns[ix]] in (65535,seen[ids])
                    cells[columns[ix]]=seen[ids]
            if any(i!=65535 for i in cells):
                directory[gid*4+mode]=len(offsets)
                offsets.extend(cells)
    assert len(palette)<32768
    assert len(offsets)<65535 and len(vectors)<131070
    index=bytes(columns)+struct.pack('<%dH'%(len(directory)+len(offsets)),*directory,*offsets)
    return (index,bytes(vectors),b''.join(struct.pack('<Hhhh',*p) for p in palette),
            masks(f,old,{p[0] for p in palette}|{52,202,512,513,488,501}))

def kerning(f):
    # The first two pair lookups are disjoint in this font.
    n=len(f.names)
    assert n==679
    left,adjust,flags=bytearray(n),bytearray(n),bytearray(n)
    direct,group=(f.gp[i].SubTable[0] for i in (0,1))
    assert f.gp[0].LookupFlag==0 and f.gp[1].LookupFlag==8
    assert f.ids[direct.Coverage.glyphs[0]]==6
    for v in direct.PairSet[0].PairValueRecord:
        adjust[f.ids[v.SecondGlyph]]=-v.Value1.XAdvance
    assert sum(bool(i) for i in adjust)==47
    assert group.Class1Record[0].Class2Record[1].Value1.XAdvance==-18
    for i,g in enumerate(f.names):
        flags[i]=(2 if f.classes.get(g)==3 else 0)|group.ClassDef2.classDefs.get(g,0)
    # One bit per actual attachment. Zero displacement alone is ambiguous.
    matrix=bytearray(88)
    for i,g in enumerate(group.Coverage.glyphs,1):
        left[f.ids[g]]=i
        bits=0
        for li in (2,3,4):
            t=f.gp[li].SubTable[0]
            if g not in t.BaseCoverage.glyphs:continue
            b=t.BaseArray.BaseRecord[t.BaseCoverage.glyphs.index(g)]
            for glyph,mark in zip(t.MarkCoverage.glyphs,t.MarkArray.MarkRecord):
                if b.BaseAnchor[mark.Class]:bits|=1<<f.ids[glyph]
        matrix.extend(bits.to_bytes(88,'little'))
    return bytes(left+adjust+flags+matrix)
