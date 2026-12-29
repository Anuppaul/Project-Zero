"""Independent external font-unit, cluster, native CLI and refusal tests."""
import ctypes as C,mmap,struct,sys,json,random,subprocess,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r30cc'))
from font_data import Font,FONT,SUFFIXES
from hb_oracle import Oracle
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(i if isinstance(i,Path) else H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def main():
    o=Oracle(FONT);f=Font();info=json.loads((H/'font.json').read_text());symbols=list(map(chr,info['added_scalars']))
    asset=(H/'fixtures/mixed.pzb').read_bytes();tab=C.create_string_buffer(asset)
    g=(R/'r30cb/fixtures/grapheme.pzg').read_bytes();gt=C.create_string_buffer(g)
    desc=(Q*4)(C.addressof(tab),len(asset),C.addressof(gt),len(g))
    unit=native(171,P,Q,P,Q,P,Q);run=native(172,P,Q,P,Q,P,Q);document=native(173,P,Q,P,Q,P,Q);key=native(176,Q,Q)
    counts={}
    def hb(s):
        out=[];base=0
        for i,t in enumerate(s.split('\n')):
            raw=t.encode();gs=o.run(t);n=C.c_uint32();p=o.info(o.buf,C.byref(n));clusters=[p[j].cluster for j in range(n.value)]
            ends=dict(zip(sorted(set(clusters)),sorted(set(clusters))[1:]+[len(raw)]))
            out.extend((*q,base+c,base+ends[c]) for q,c in zip(gs,clusters))
            base+=len(raw)
            if i<s.count('\n'):out.append((0xffffffff,0,0,0,base,base+1));base+=1
        return b''.join(struct.pack('<IiiiII',*x) for x in out)
    def check(s):
        raw=s.encode();want=hb(s);out=C.create_string_buffer(b'Z'*(len(want)+2),len(want)+2);buf=C.create_string_buffer(raw)
        n=len(want)//24
        r=document(buf,len(raw),desc,32,C.byref(out,1) if n else None,n)
        assert r==n and (out.raw==b'Z'+want+b'Z'),(s,r,n,list(struct.iter_unpack('<IiiiII',out.raw[1:-1])),list(struct.iter_unpack('<IiiiII',want)))
        assert document(buf,len(raw),desc,32,None,0)==n
        if '\n' not in s:
            assert run(buf,len(raw),desc,32,C.byref(out,1) if n else None,n)==n and out.raw==b'Z'+want+b'Z'
        return want
    for s in symbols:
        raw=s.encode();expected=o.run(s);assert len(expected)==1 and expected[0][0]==f.ids[f.cmap[ord(s)]]
        for initial in (0,1):
            out=C.create_string_buffer(b'Z'*18,18)
            assert unit(raw,len(raw),tab,initial,C.byref(out,1),1)==1 and out.raw==b'Z'+struct.pack('<Iiii',*expected[0])+b'Z'
        check(s)
    counts['new_singleton_scalars']=len(symbols);counts['native_unit_initial_medial']=2*len(symbols)
    for a in symbols:
        for b in symbols:check(a+b)
    counts['exhaustive_symbol_pairs']=len(symbols)**2
    words=['ক','কে','কৈ','কৌ','ক্ষ','ক্ষে','বাংলা','বাংলাদেশ','শিক্ষা','প্রগতি','স্কুল','জ্ঞান','১২৩']
    for a in symbols:
        for b in words:
            for s in (a+b,b+a,b+a+b,a+b+a):check(s)
    counts['mixed_word_symbol_contexts']=len(symbols)*len(words)*4
    # Existing Bengali digits also start an initial prebase form.
    for d in '০১২৩৪৫৬৭৮৯':
        for w in ['কে','কৈ','কৌ','ক্ষে','কো']:check(d+w)
    counts['digit_prebase_contexts']=50
    rng=random.Random(30015);pool=symbols+words+[' ','।','॥','\n']
    samples=[]
    # Use explicit separators between words, so this qualification is
    # bounded to the known Bengali recipe grammar and punctuation contexts.
    for i in range(2000):
        s=' '.join(rng.choices(pool,k=rng.randrange(1,18)));v=check(s)
        if i<128:samples.append((s,v))
    counts['seeded_mixed_documents']=2000
    cases=['','“বাংলা” (১২৩) ₹1,234.56','৳১২,৩৪৫.৬৭ — শিক্ষা','কে…কৈ—কৌ','[১২৩]\n(456)\n\nপ্রগতি','1'*1024,' '*1024,'বাংলা—শিক্ষা\n◌']
    for s in cases:samples.append((s,check(s)))
    counts['targeted_and_capacity_documents']=len(cases)
    for s,want in samples:
        p=subprocess.run([H/'fixtures/mixed-shape'],input=s.encode(),capture_output=True,timeout=5);assert p.returncode==0 and p.stdout==want and not p.stderr
    counts['actual_cli_exact']=len(samples)
    for raw in [b'A',b'$',b'@',b'\xff',b' '*1025,'😀'.encode(),'◌ে'.encode(),'ক্খ'.encode(),'ᬅ'.encode(),'א'.encode()]:
        buf=C.create_string_buffer(raw);out=C.create_string_buffer(b'Z'*1024,1024)
        assert document(buf,len(raw),desc,32,out,42)<0 and out.raw==b'Z'*1024,(raw,)
        p=subprocess.run([H/'fixtures/mixed-shape'],input=raw,capture_output=True,timeout=5);assert p.returncode==2 and not p.stdout
    counts['atomic_document_and_cli_refusals']=10
    s='“বাংলা”'.encode();buf=C.create_string_buffer(s);out=C.create_string_buffer(b'Z'*256,256)
    for d,cap,err in [(desc,1,-28),((Q*4)(desc[0],desc[1]-1,desc[2],desc[3]),10,-22)]:
        assert document(buf,len(s),d,32,out,cap)==err and out.raw==b'Z'*256
    counts['extent_capacity_refusals']=2
    # Earlier unit grammar must be byte-exact for every retained key,
    # including rejected suffixes. The run-level digit boundary fix is
    # separately tested against HarfBuzz above.
    olddata=(R/'r30cc/fixtures/bengali.pzb').read_bytes();oldtab=C.create_string_buffer(olddata)
    oldunit=native(R/'r30cc/fixtures/138.bin',P,Q,P,Q,P,Q)
    _,n,_=struct.unpack_from('<8sII',olddata);total=0
    for k,gid in struct.iter_unpack('<II',olddata[16:16+n*8]):
        nbase=k>>24
        if nbase==1 and k&255>=128:base={128:" ",129:"।",130:"॥"}[k&255]
        else:base="্".join(chr(0x980+((k>>(7*i))&127)) for i in range(nbase))
        for suff in SUFFIXES:
            raw=(base+suff).encode()
            for init in (0,1):
                a=C.create_string_buffer(b'Z'*48,48);b=C.create_string_buffer(b'Z'*48,48)
                r=oldunit(raw,len(raw),oldtab,init,a,3)
                assert unit(raw,len(raw),tab,init,b,3)==r and a.raw==b.raw,(base,suff,init)
                total+=1
    counts['legacy_unit_exact_cases']=total
    # Compare old and expanded mask records ignoring relocated payload offsets.
    oldmask=(R/'r30cc/fixtures/bengali.pzm').read_bytes();mask=(H/'fixtures/mixed.pzm').read_bytes()
    atlas=C.create_string_buffer(mask);ras=native(174,P,Q,P,Q,P,Q);legacy=0
    for i in range(679):
        a=struct.unpack_from('<IHHhhI',oldmask,16+i*16);b=struct.unpack_from('<IHHhhI',mask,16+i*16)
        if a[0]:
            assert a[1:]==b[1:] and oldmask[a[0]:a[0]+a[-1]]==mask[b[0]:b[0]+b[-1]]
            legacy+=1
    counts['old_atlas_glyphs_exact']=legacy
    def scale(x):return (abs(x)*32+500)//1000*(1 if x>=0 else -1)
    for i in range(200):
        st=rng.choice(symbols)+rng.choice(words)+rng.choice(symbols);record=hb(st);gs=list(struct.iter_unpack('<IiiiII',record))
        w,h=384,64;x,y=32,42;color=0x382f48;opacity=rng.randrange(257)
        initial=0xeee1d1;pixels=[initial]*(w*h);pen=0
        for gid,adv,dx,dy,lo,hi in gs:
            off,gw,gh,bx,by,size=struct.unpack_from('<IHHhhI',mask,16+gid*16)
            xx=x+scale(pen+dx)+bx;yy=y-scale(dy)+by;assert 0<=xx<=w-gw and 0<=yy<=h-gh
            for row in range(gh):
                for col in range(gw):
                    q=mask[off+row*gw+col];alpha=((q+(q>>7))*opacity)>>8
                    pos=(yy+row)*w+xx+col
                    v=pixels[pos];pixels[pos]=sum((((v>>k&255)*(256-alpha)+(color>>k&255)*alpha)>>8)<<k for k in (0,8,16,24))
            pen+=adv
        dst=(C.c_uint32*(w*h))(*([initial]*(w*h)));d=C.create_string_buffer(struct.pack('<6I3Q',w,h,x,y,color,opacity,C.addressof(atlas),len(mask),0));rec=C.create_string_buffer(record)
        assert ras(dst,w*h,d,48,rec,len(gs))==pen and list(dst)==pixels,(st,opacity)
    counts['mixed_native_raster_pixel_cases']=200
    # Key ABI exact, including modifier refusal and legacy shortcuts.
    n=0
    for c in symbols:
        cp=ord(c)
        ks=[cp] if cp<128 else [0x1000000|cp]+([cp] if cp<=255 else [])
        for k in ks:
            raw=c.encode();expected=6|(len(raw)<<16)|(int.from_bytes(raw,'little')<<32)
            assert key(k,0)==expected and key(k,1)==expected,(c,k,key(k,0),expected)
            for mod in (4,8,32,64,128):assert key(k,mod)==0
            n+=7
    assert key(ord('c'),4)==9 and key(0xff0d,0)==0x0000000a00010006
    counts['keysym_cases']=n+2
    o.close();return counts
if __name__=='__main__':
    r=main();print(json.dumps(r,indent=2),flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+'\n')
