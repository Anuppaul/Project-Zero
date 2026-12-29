"""Independent UCD defaults, font tables and external HarfBuzz differential."""
import ctypes as C,mmap,struct,sys,json,random,gzip,itertools,subprocess
from pathlib import Path
from fontTools.ttLib import TTFont
H=Path(__file__).resolve().parent;R=H.parent
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64;U=C.c_uint;I=C.c_int
maps=[]
FONT=H/'source/NotoNaskhArabic-Regular.ttf'
F=TTFont(FONT);N=len(F.getGlyphOrder());CMAP=F.getBestCmap();TYPES='URLDCT'
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0;maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def joining_oracle():
    p=bytearray(0x110000);start=None
    for row in gzip.decompress((R/'r30cx/source/UnicodeData.txt.gz').read_bytes()).decode().splitlines():
        f=row.split(';');cp=int(f[0],16)
        if f[1].endswith(', First>'):start=cp;continue
        lo=start if f[1].endswith(', Last>') else cp;start=None
        if f[2] in ('Mn','Me','Cf'):p[lo:cp+1]=bytes([5])*(cp-lo+1)
    for row in gzip.decompress((H/'source/ArabicShaping.txt.gz').read_bytes()).decode().splitlines():
        row=row.split('#')[0].strip()
        if not row:continue
        cp,_,t,_=map(str.strip,row.split(';'));p[int(cp,16)]=TYPES.index(t)
    return p
JT=joining_oracle()
def glyph_oracle(cp,form):
    name=CMAP.get(cp)
    if name is None:return None
    if form:
        ix={1:11,2:12,3:13}[form]
        for sub in F['GSUB'].table.LookupList.Lookup[ix].SubTable:
            if name in sub.mapping:name=sub.mapping[name];break
    return F.getGlyphID(name),F['hmtx'][name][0]
sub=F['GPOS'].table.LookupList.Lookup[0].SubTable[0]
BASE={F.getGlyphID(n):r.BaseAnchor for n,r in zip(sub.BaseCoverage.glyphs,sub.BaseArray.BaseRecord)}
MARK={F.getGlyphID(n):r for n,r in zip(sub.MarkCoverage.glyphs,sub.MarkArray.MarkRecord)}
def anchor_oracle(b,m):
    if b not in BASE or m not in MARK:return None
    r=MARK[m];a=BASE[b][r.Class]
    if a is None:return None
    return a.XCoordinate-r.MarkAnchor.XCoordinate,a.YCoordinate-r.MarkAnchor.YCoordinate
def expected(cps,ends):
    masks=[0]*len(cps);runs=[0]*len(cps)
    for run,(a,b) in enumerate(zip([0]+ends,ends)):
        runs[a:b]=[run]*(b-a)
        active=[i for i in range(a,b) if JT[cps[i]]!=5]
        for i,k in zip(active,active[1:]):
            if JT[cps[i]] in (2,3,4) and JT[cps[k]] in (1,3,4):masks[i]|=2;masks[k]|=1
    records=[]
    for i,cp in enumerate(cps):
        t=JT[cp];form=masks[i] if t in (1,2,3) else 0
        if cp in (0x200c,0x200d):gid,adv,flags=65535,0,2
        else:
            g=glyph_oracle(cp,form)
            gid,adv,flags=(*g,0) if g is not None else (65535,0,1)
        records.append(struct.pack('<IHHHBBBBH',cp,gid,adv,runs[i],t,masks[i],form,flags,0))
    return b''.join(records)
class Info(C.Structure):_fields_=[('gid',U),('mask',U),('cluster',U),('v1',U),('v2',U)]
class Pos(C.Structure):_fields_=[('xa',I),('ya',I),('xo',I),('yo',I),('v',U)]
def harfbuzz():
    h=C.CDLL('libharfbuzz.so.0')
    def bind(n,r,*args):
        f=getattr(h,n);f.restype=r;f.argtypes=args;return f
    blob=bind('hb_blob_create_from_file',P,C.c_char_p)(str(FONT).encode())
    face=bind('hb_face_create',P,P,U)(blob,0);font=bind('hb_font_create',P,P)(face);bind('hb_ot_font_set_funcs',None,P)(font)
    create=bind('hb_buffer_create',P);add=bind('hb_buffer_add_utf8',None,P,C.c_char_p,I,U,I);guess=bind('hb_buffer_guess_segment_properties',None,P);shape=bind('hb_shape',None,P,P,P,U)
    infos=bind('hb_buffer_get_glyph_infos',C.POINTER(Info),P,C.POINTER(U));pos=bind('hb_buffer_get_glyph_positions',C.POINTER(Pos),P,C.POINTER(U));destroy=bind('hb_buffer_destroy',None,P)
    def oracle(s):
        b=create();v=s.encode();add(b,v,len(v),0,len(v));guess(b);shape(font,b,None,0);n=U();ii=infos(b,C.byref(n));pp=pos(b,C.byref(n));out=[(ii[i].gid,pp[i].xa,pp[i].xo,pp[i].yo) for i in range(n.value)];destroy(b);return out
    def close():
        bind('hb_font_destroy',None,P)(font);bind('hb_face_destroy',None,P)(face);bind('hb_blob_destroy',None,P)(blob)
    return oracle,close
def main():
    j=native(204,Q);g=native(205,Q,Q);s=native(206,P,Q,P,Q,P,Q);a=native(207,Q,Q);t=native(208,P,Q,P,Q)
    scalar=missing=0
    for cp in range(0x110000):
        if 0xd800<=cp<=0xdfff:continue
        assert j(cp)==JT[cp],(hex(cp),j(cp),JT[cp]);scalar+=1
        if cp not in CMAP:assert g(cp,0)==-2;missing+=1
    glyph_cases=0
    for cp in CMAP:
        for form in range(4):
            gid,adv=glyph_oracle(cp,form);assert g(cp,form)==gid+(adv<<16),(cp,form);glyph_cases+=1
    anchor_cases=anchor_present=0
    for b in range(N):
        for m in range(N):
            v=anchor_oracle(b,m);want=-2 if v is None else (v[0]&65535)|((v[1]&65535)<<16)
            assert a(b,m)==want,(b,m,v,a(b,m));anchor_cases+=1;anchor_present+=v is not None
    def check(cps,ends):
        n=len(cps);raw=struct.pack('<'+'I'*n,*cps);e=(C.c_uint32*len(ends))(*ends);w=expected(cps,ends);o=C.create_string_buffer(b'Z'*(n*16+2),n*16+2)
        got=s(raw,n,e if ends else None,len(ends),C.byref(o,1) if n else None,n)
        assert got==n and o.raw==b'Z'+w+b'Z',(cps,ends,got,list(struct.iter_unpack('<IHHHBBBBH',o.raw[1:-1])),list(struct.iter_unpack('<IHHHBBBBH',w)))
        return w
    hand=[('',[],[]),('ببب',[3],[2,3,1]),('بَب',[3],[2,0,1]),('ب\u200cب',[3],[0,0,0]),('ب\u200dب',[3],[2,3,1]),('با',[2],[2,1]),('اب',[2],[0,0]),('بب',[1,2],[0,0]),('بَ ب',[4],[0,0,0,0]),('ـبـ',[3],[2,3,1]),('ب\u200d',[2],[2,1]),('\u200dب',[2],[2,1]),('ب\u200dب',[1,3],[0,2,1])]
    for txt,ends,mask in hand:
        w=check(list(map(ord,txt)),ends);assert [r[5] for r in struct.iter_unpack('<IHHHBBBBH',w)]==mask
    reps=[JT.index(k) for k in range(6)];short=0
    for n in range(1,5):
        for seq in itertools.product(reps,repeat=n):
            for mask in range(1<<(n-1)):
                ends=[i for i in range(1,n) if mask&(1<<(i-1))]+[n]
                check(list(seq),ends);short+=1
    rng=random.Random(30204);pool=list(CMAP)+[i for i,v in enumerate(JT) if v in (1,2,3,4,5)];rand=0
    for k in range(1600):
        cps=rng.choices(pool,k=rng.randrange(1,180));n=len(cps);ends=sorted(rng.sample(range(1,n),min(n-1,rng.randrange(0,12))))+[n]
        check(cps,ends);rand+=1
    hb,close=harfbuzz();hb_forms=hb_marks=0;cli=[]
    try:
        for k in range(1,5):
            for seq in itertools.product('بتثن',repeat=k):
                txt=''.join(seq);cps=list(map(ord,txt));raw=txt.encode();w=check(cps,[k]);rr=list(struct.iter_unpack('<IHHHBBBBH',w));o=C.create_string_buffer(k*16)
                assert t(raw,len(raw),o,k)==k and o.raw==w
                actual=[(r[1],r[2],0,0) for r in reversed(rr)];assert actual==hb(txt),(txt,actual,hb(txt));hb_forms+=1
                if hb_forms%11==0:cli.append((raw,w))
        for base in 'بتثن':
            for mark in 'َُِّْ':
                txt=base+mark;rr=list(struct.iter_unpack('<IHHHBBBBH',check(list(map(ord,txt)),[2])))
                b,m=rr;v=a(b[1],m[1]);assert v>=0
                dx,dy=struct.unpack('<hh',struct.pack('<I',v));actual=[(m[1],m[2],dx,dy),(b[1],b[2],0,0)];assert actual==hb(txt),(txt,actual,hb(txt));hb_marks+=1
    finally:close()
    o=C.create_string_buffer(b'Z'*16384,16384);raw=struct.pack('<2I',1576,1576);e=(C.c_uint32*1)(2);bad=0
    for cp in (0xd800,0xdfff,0x110000,2**64-1):assert j(cp)==-22 and g(cp,0)==-22;bad+=2
    for arg in (4,2**64-1):assert g(1576,arg)==-22;bad+=1
    for b,m in [(N,1),(1,N),(2**64-1,1)]:assert a(b,m)==-22;bad+=1
    for ends in [[],[0,2],[1,1],[3],[1],[1,2,3]]:
        ee=(C.c_uint32*len(ends))(*ends);assert s(raw,2,ee,len(ends),o,1024)==-22 and o.raw==b'Z'*16384;bad+=1
    for args,err in [((None,2,e,1,o,1024),-22),((raw,2,None,1,o,1024),-22),((raw,2,e,1,o,1),-28),((raw,1025,e,1,o,1024),-22),((raw,2,e,1,P(2**64-4),1024),-22),((raw,2,e,1,None,2),-22),((raw,2,e,1,o,0),-22),((raw,2,P(2**64-3),1,o,1024),-22)]:
        assert s(*args)==err and o.raw==b'Z'*16384;bad+=1
    for cp in (0xd800,0x110000,0xffffffff):
        rr=struct.pack('<2I',1576,cp);assert s(rr,2,e,1,o,1024)==-22 and o.raw==b'Z'*16384;bad+=1
    badutf=[b'\xff',b'A\xff',b'\xed\xa0\x80',b'\xc0\x80',b'a'*1025]
    for raw in badutf:assert t(raw,len(raw),o,1024)<0 and o.raw==b'Z'*16384;bad+=1
    assert s(struct.pack('<2I',1576,1576),2,e,1,None,0)==2 and t(b'',0,None,0)==0
    cps=[1576]+[1614]*1022+[1576];raw=struct.pack('<1024I',*cps);e=(C.c_uint32*1)(1024);buf=C.create_string_buffer(raw+bytes(12288),16384);assert s(buf,1024,e,1,buf,1024)==1024 and buf.raw==expected(cps,[1024])
    cps=[1576]*1024;raw=struct.pack('<1024I',*cps);ends=list(range(1,1025));buf=C.create_string_buffer(16384);e=(C.c_uint32*1024).from_buffer(buf);e[:]=ends;assert s(raw,1024,e,1024,buf,1024)==1024 and buf.raw==expected(cps,ends)
    exe=H/'fixtures/arabic-shape'
    for raw,w in cli:
        p=subprocess.run([exe],input=raw,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(0,w,b'')
    for raw in badutf:
        p=subprocess.run([exe],input=raw,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'')
    result=dict(all_valid_scalar_joining_type_cases=scalar,missing_glyph_cases=missing,font_cmap_scalars=len(CMAP),contextual_gid_advance_cases=glyph_cases,all_glyph_pair_anchor_cases=anchor_cases,available_anchor_pairs=anchor_present,hand_vectors=len(hand),exhaustive_short_run_cases=short,random_run_cases=rand,harfbuzz_contextual_form_cases=hb_forms,harfbuzz_mark_position_cases=hb_marks,invalid_cases=bad,query_cases=2,maximum_alias_cases=2,actual_cli_cases=len(cli)+len(badutf))
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
