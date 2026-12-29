"""Offline compile selected Noto OpenType GSUB/GPOS rules, qualify with external HB.
No word/string render cache; base substitute rules and per-glyph context recipes.
"""
from pathlib import Path
import hashlib,struct,itertools,json,sys
from fontTools.ttLib import TTFont
from hb_oracle import Oracle
ROOT=Path(__file__).resolve().parent
FONT=ROOT/"source/NotoSansBengali-Regular.ttf"
PIN="9bb35b3547829ecc42041b6017e87fd4c5f1da1edcd00f59171777050f346018"
STAGES=(1,2,5,7,9,10,11,12,17)
# Bengali matras + anusvara/candrabindu/visarga, terminal virama; AA+anusvara special.
SUFFIXES=("",*map(chr,(0x981,0x982,0x983,0x9be,0x9bf,0x9c0,0x9c1,0x9c2,0x9c3,0x9c4,0x9c7,0x9c8,0x9cb,0x9cc,0x9cd,0x9e2,0x9e3)),"াং")
def suffix_id(s):return 0 if not s else (127 if len(s)==2 else ord(s)-0x980)
def base_key(s):
    if s in (" ","।","॥"):return (1<<24)+{" ":128,"।":129,"॥":130}[s]
    c=[ord(x)-0x980 for x in s if x!="্"];assert 1<=len(c)<=3 and all(0<=x<128 for x in c)
    return (len(c)<<24)+sum(x<<(7*i) for i,x in enumerate(c))
class Font:
    def __init__(self,path=FONT):
        assert hashlib.sha256(path.read_bytes()).hexdigest()==PIN
        self.path=path;self.f=TTFont(path);self.names=self.f.getGlyphOrder();self.ids={g:i for i,g in enumerate(self.names)}
        self.cmap=self.f.getBestCmap();self.gs=self.f["GSUB"].table.LookupList.Lookup;self.gp=self.f["GPOS"].table.LookupList.Lookup
        self.metrics=self.f["hmtx"];self.classes=self.f["GDEF"].table.GlyphClassDef.classDefs
    def lig(self,g,stages):
        for i in stages:
            s=self.gs[i].SubTable[0];out=[];j=0
            while j<len(g):
                for r in s.ligatures.get(g[j],[]):
                    if g[j+1:j+1+len(r.Component)]==r.Component:
                        out.append(r.LigGlyph);j+=1+len(r.Component);break
                else:out.append(g[j]);j+=1
            g=out
        return g
    def context(self,g,lookup):
        s=self.gs[lookup].SubTable[0]
        # Only contextual records dispatching single substitutions; scoped grammar has no multiple substitution.
        for i in range(len(g)):
            if g[i] not in s.Coverage.glyphs:continue
            if self.gs[lookup].LookupType==5 and s.Format==2:
                cd=s.ClassDef.classDefs;k=cd.get(g[i],0);rs=s.SubClassSet[k]
                if not rs:continue
                rules=rs.SubClassRule
                def match(r):return i+len(r.Class)<len(g) and [cd.get(v,0) for v in g[i+1:i+1+len(r.Class)]]==r.Class
            elif self.gs[lookup].LookupType==5 and s.Format==1:
                rs=s.SubRuleSet[s.Coverage.glyphs.index(g[i])]
                if not rs:continue
                rules=rs.SubRule
                def match(r):return g[i+1:i+1+len(r.Input)]==r.Input
            elif self.gs[lookup].LookupType==6 and s.Format==2:
                ic=s.InputClassDef.classDefs;bc=s.BacktrackClassDef.classDefs;lc=s.LookAheadClassDef.classDefs
                rs=s.ChainSubClassSet[ic.get(g[i],0)]
                if not rs:continue
                rules=rs.ChainSubClassRule
                def match(r):
                    return i>=len(r.Backtrack) and [bc.get(g[i-1-j],0) for j in range(len(r.Backtrack))]==r.Backtrack and [ic.get(v,0) for v in g[i+1:i+1+len(r.Input)]]==r.Input and [lc.get(v,0) for v in g[i+1+len(r.Input):i+1+len(r.Input)+len(r.LookAhead)]]==r.LookAhead
            else:raise AssertionError(lookup)
            for r in rules:
                if match(r):
                    for rec in r.SubstLookupRecord:
                        l=self.gs[rec.LookupListIndex];k=i+rec.SequenceIndex
                        if l.LookupType==1:g[k]=l.SubTable[0].mapping.get(g[k],g[k])
                        elif l.LookupType==2:g[k:k+1]=l.SubTable[0].mapping.get(g[k],[g[k]])
                        else:raise AssertionError((lookup,rec.LookupListIndex))
                    break
        return g
    def shape_recipe(self,base,suffix,initial):
        if suffix in ("ো","ৌ"):
            g=[self.cmap[0x9c7],base,self.cmap[0x9be if suffix=="ো" else 0x9d7]]
        elif suffix in ("ি","ে","ৈ"):g=[self.cmap[ord(suffix)],base]
        else:g=[base]+[self.cmap[ord(c)] for c in suffix]
        if initial and g[0] in self.gs[13].SubTable[0].mapping:g[0]=self.gs[13].SubTable[0].mapping[g[0]]
        # Ordered supported GSUB features for the small grammar.
        for i in (18,21,23,25,27,28,30,35,37,38,39,43,49,52):
            if self.gs[i].LookupType==4:g=self.lig(g,(i,))
            else:g=self.context(g,i)
        if len(g)>3:return None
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
        return [tuple(p) for p in pos]
def compile_font(path=FONT):
    f=Font(path);o=Oracle(path);base={}
    cons=[cp for cp in f.cmap if 0x995<=cp<=0x9b9 or cp in (0x9dc,0x9dd,0x9df,0x9f0,0x9f1)]
    for n in (1,2,3):
        for c in itertools.product(cons,repeat=n):
            s="্".join(map(chr,c));g=f.lig([f.cmap[ord(x)] for x in s],STAGES)
            if len(g)==1 and o.run(s)==[(f.ids[g[0]],f.metrics[g[0]][0],0,0)]:base[s]=g[0]
    for cp in list(range(0x985,0x995))+[0x980,0x9bd,0x9ce,0x9e0,0x9e1]+list(range(0x9e6,0x9f0))+[0x20,0x964,0x965]:
        if cp not in f.cmap:continue
        g=f.cmap[cp];s=chr(cp)
        if o.run(s)==[(f.ids[g],f.metrics[g][0],0,0)]:base[s]=g
    groups={}
    for s,g in base.items():groups.setdefault(g,[]).append(s)
    recipes={};nchecks=0
    for g,ss in sorted(groups.items()):
        for suff in SUFFIXES:
            # Limit independent vowels and digits to no suffix or nasal/visarga marks.
            if any(s in (" ","।","॥") for s in ss) and suff:continue
            if suff and any(len(s)==1 and ord(s) not in cons for s in ss) and suff not in ("ঁ","ং","ঃ"):continue
            for init in (0,1):
                run=f.shape_recipe(g,suff,init)
                if not run:continue
                ok=True
                for s in ss:
                    # Compare isolated initial or medial following an independently advancing Bengali base.
                    text=s+suff if init else "ক"+s+suff
                    actual=o.run(text);nchecks+=1
                    if not init:
                        if not actual or actual[0]!=(f.ids["kabeng"],f.metrics["kabeng"][0],0,0):ok=False;break
                        actual=actual[1:]
                    if run!=actual:ok=False;break
                if ok:recipes[(f.ids[g]<<8)|(suffix_id(suff)<<1)|init]=run
    # Every retained base must have a plain initial recipe. Medial kerning may disqualify some.
    base={s:g for s,g in base.items() if ((f.ids[g]<<8)|1) in recipes}
    b=sorted((base_key(s),f.ids[g]) for s,g in base.items());assert len(set(k for k,v in b))==len(b)
    blob=struct.pack("<8sII",b"PZBNG001",len(b),len(recipes))+b"".join(struct.pack("<II",*r) for r in b)
    for k,run in sorted(recipes.items()):
        blob+=struct.pack("<IHH",k,len(run),0)+b"".join(struct.pack("<Hhhh",*r) for r in run)+bytes((3-len(run))*8)
    info={"font_sha256":PIN,"hb_version":o.version,"base_rules":len(b),"unique_base_glyphs":len(groups),"recipes":len(recipes),"qualification_comparisons":nchecks,"glyph_count":len(f.names),"shape_sha256":hashlib.sha256(blob).hexdigest(),"bytes":len(blob)}
    o.close();return blob,info
if __name__=="__main__":
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);data,info=compile_font();(out/"bengali.pzb").write_bytes(data);(out.parent/"font-evidence.json").write_text(json.dumps(info,indent=2)+"\n");print(info)
