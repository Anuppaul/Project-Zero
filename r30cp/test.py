"""Native fallback selection, kerning, cluster, pixels, ABI and linked CLI."""
import ctypes as C,mmap,struct,sys,json,random,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
from mixed_oracle import Mixed
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(i if isinstance(i,Path) else H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def main():
    o=Mixed();info=o.info;chars=list(map(chr,info['fallback_scalars']));aliases=list(info['canonical_pairs'])
    asset=(H/'fixtures/fallback.pzb').read_bytes();tab=C.create_string_buffer(asset)
    g=(R/'r30cb/fixtures/grapheme.pzg').read_bytes();gt=C.create_string_buffer(g)
    desc=(Q*4)(C.addressof(tab),len(asset),C.addressof(gt),len(g))
    unit=native(179,P,Q,P,Q,P,Q);run=native(180,P,Q,P,Q,P,Q);document=native(181,P,Q,P,Q,P,Q);key=native(185,Q,Q)
    counts={}
    def hb(s):
        out=[];base=0;parts=s.split('\n')
        for i,t in enumerate(parts):
            out.extend((*q[:4],base+q[4],base+q[5]) for q in o.records(t));base+=len(t.encode())
            if i<len(parts)-1:out.append((0xffffffff,0,0,0,base,base+1));base+=1
        return b''.join(struct.pack('<IiiiII',*q) for q in out)
    def check(s,also_run=True):
        raw=s.encode();want=hb(s);out=C.create_string_buffer(b'Z'*(len(want)+2),len(want)+2);buf=C.create_string_buffer(raw);n=len(want)//24
        r=document(buf,len(raw),desc,32,C.byref(out,1) if n else None,n)
        assert r==n and out.raw==b'Z'+want+b'Z',(s,r,n,list(struct.iter_unpack('<IiiiII',out.raw[1:-1])),list(struct.iter_unpack('<IiiiII',want)))
        assert document(buf,len(raw),desc,32,None,0)==n
        if also_run and '\n' not in s:assert run(buf,len(raw),desc,32,C.byref(out,1) if n else None,n)==n and out.raw==b'Z'+want+b'Z'
        return want
    for s in chars+aliases:
        raw=s.encode();want=hb(s);assert len(want)==24
        for initial in (0,1):
            out=C.create_string_buffer(b'Z'*18,18)
            assert unit(raw,len(raw),tab,initial,C.byref(out,1),1)==1 and out.raw==b'Z'+want[:16]+b'Z',(s,)
        check(s)
    counts.update(fallback_scalars=len(chars),canonical_aliases=len(aliases),unit_initial_medial=2*(len(chars)+len(aliases)))
    # Exhaustively check every selected fallback glyph pair against
    # independent HB with liga/clig disabled and kerning enabled.
    kerned=0
    for a in chars:
        for b in chars:
            got=check(a+b,False);k=struct.unpack_from('<i',got,4)[0]
            kerned+=k!=struct.unpack_from('<i',hb(a),4)[0]
    counts.update(exhaustive_fallback_pairs=len(chars)**2,nonzero_pair_adjustments=kerned)
    assert kerned==info['kern_nonzero']
    primary=['বাংলা','কে','কৈ','ক্ষ','১২৩','“','”','—','₹','।',' ']
    for a in chars+aliases:
        for b in primary:
            check(a+b);check(b+a)
    counts['cross_font_contexts']=2*(len(chars)+len(aliases))*len(primary)
    rng=random.Random(30185);samples=[]
    for i in range(2000):
        s=' '.join(rng.choices(chars+aliases+primary+['\n','AVATAR','office','World'],k=rng.randrange(1,18)));v=check(s)
        if i<128:samples.append((s,v))
    counts['seeded_mixed_documents']=2000
    cases=['','বাংলা English AVATAR','Project Zero — বাংলা','office ffi fl','Café Café','A\u030a Å','বাংলাAVকে','A'*1024,'é'*512,'ক\nEnglish\n\nবাংলা $100 @home & work']
    for s in cases:samples.append((s,check(s)))
    counts['targeted_capacity_documents']=len(cases)
    for s,want in samples:
        p=subprocess.run([H/'fixtures/fallback-shape'],input=s.encode(),capture_output=True,timeout=5);assert p.returncode==0 and p.stdout==want and not p.stderr
    counts['actual_cli_exact']=len(samples)
    for raw in [b'\xff',b' '*1025,'😀'.encode(),'◌ে'.encode(),'ক্খ'.encode(),'ᬅ'.encode(),'א'.encode(),'a\u0301\u0301'.encode(),'α'.encode(),'中'.encode()]:
        buf=C.create_string_buffer(raw);out=C.create_string_buffer(b'Z'*1024,1024)
        assert document(buf,len(raw),desc,32,out,42)<0 and out.raw==b'Z'*1024,(raw,)
        p=subprocess.run([H/'fixtures/fallback-shape'],input=raw,capture_output=True,timeout=5);assert p.returncode==2 and not p.stdout
    counts['atomic_document_and_cli_refusals']=10
    s='AV বাংলা'.encode();buf=C.create_string_buffer(s);out=C.create_string_buffer(b'Z'*256,256)
    for d,cap,err in [(desc,1,-28),((Q*4)(desc[0],desc[1]-1,desc[2],desc[3]),10,-22)]:
        assert document(buf,len(s),d,32,out,cap)==err and out.raw==b'Z'*256
    counts['extent_capacity_refusals']=2
    # All prior primary-unit keys and suffixes preserve exact behavior.
    from font_data import SUFFIXES
    olddata=(R/'r30co/fixtures/mixed.pzb').read_bytes();oldtab=C.create_string_buffer(olddata)
    oldunit=native(R/'r30co/fixtures/171.bin',P,Q,P,Q,P,Q)
    _,n,_=struct.unpack_from('<8sII',olddata);total=0
    for k,gid in struct.iter_unpack('<II',olddata[16:16+n*8]):
        tag=k>>24
        if tag==4:base=chr(k&0xffffff)
        elif tag==1 and k&255>=128:base={128:" ",129:"।",130:"॥"}[k&255]
        else:base="্".join(chr(0x980+((k>>(7*i))&127)) for i in range(tag))
        for suff in SUFFIXES:
            raw=(base+suff).encode()
            for init in (0,1):
                a=C.create_string_buffer(b'Z'*48,48);b=C.create_string_buffer(b'Z'*48,48)
                r=oldunit(raw,len(raw),oldtab,init,a,3)
                assert unit(raw,len(raw),tab,init,b,3)==r and a.raw==b.raw,(base,suff,init)
                total+=1
    counts['old_primary_unit_exact']=total
    # Native wrap's expanded namespace admission and guard/refusal.
    wrap=native(183,P,Q,Q,P,P,Q)
    oldwrap=native(R/'r30ch/fixtures/157.bin',P,Q,Q,P,P,Q)
    raw=hb('AV');r=C.create_string_buffer(raw);flags=C.create_string_buffer(bytes([0,0,2]))
    stops=C.create_string_buffer(b'Z'*64,64);d=C.create_string_buffer(struct.pack('<QII',C.addressof(flags),0,3))
    assert oldwrap(r,2,2,d,stops,4)==-22 and stops.raw==b'Z'*64
    assert wrap(r,2,2,d,stops,4)==3
    advance1=struct.unpack_from('<i',raw,4)[0];advance2=struct.unpack_from('<i',raw,28)[0]
    assert stops.raw[:48]==struct.pack('<12I',0,0,0,0,1,0,(advance1*32+500)//1000,1,2,0,((advance1+advance2)*32+500)//1000,2)
    assert stops.raw[48:]==b'Z'*16
    bad=C.create_string_buffer(struct.pack('<I',info['atlas_glyphs'])+raw[4:]);stops.raw=b'Z'*64
    assert wrap(bad,2,2,d,stops,4)==-22 and stops.raw==b'Z'*64
    counts['wrap_namespace_cases']=3
    # Old selected font masks and glyph indices preserved exactly.
    oldmask=(R/'r30co/fixtures/mixed.pzm').read_bytes();mask=(H/'fixtures/fallback.pzm').read_bytes()
    atlas=C.create_string_buffer(mask);ras=native(182,P,Q,P,Q,P,Q);legacy=0
    for i in range(679):
        a=struct.unpack_from('<IHHhhI',oldmask,16+i*16);b=struct.unpack_from('<IHHhhI',mask,16+i*16)
        if a[0]:
            assert a[1:]==b[1:] and oldmask[a[0]:a[0]+a[-1]]==mask[b[0]:b[0]+b[-1]];legacy+=1
    counts['old_atlas_glyphs_exact']=legacy
    def scale(x):return (abs(x)*32+500)//1000*(1 if x>=0 else -1)
    for i in range(200):
        st=rng.choice(chars+aliases)+'AV'+rng.choice(primary)+rng.choice(chars+aliases);record=hb(st);gs=list(struct.iter_unpack('<IiiiII',record))
        w,h=384,64;x,y=32,42;color=0x382f48;opacity=rng.randrange(257);initial=0xeee1d1;pixels=[initial]*(w*h);pen=0
        for gid,adv,dx,dy,lo,hi in gs:
            off,gw,gh,bx,by,size=struct.unpack_from('<IHHhhI',mask,16+gid*16)
            xx=x+scale(pen+dx)+bx;yy=y-scale(dy)+by;assert 0<=xx<=w-gw and 0<=yy<=h-gh
            for row in range(gh):
                for col in range(gw):
                    q=mask[off+row*gw+col];alpha=((q+(q>>7))*opacity)>>8;pos=(yy+row)*w+xx+col
                    v=pixels[pos];pixels[pos]=sum((((v>>k&255)*(256-alpha)+(color>>k&255)*alpha)>>8)<<k for k in (0,8,16,24))
            pen+=adv
        dst=(C.c_uint32*(w*h))(*([initial]*(w*h)));d=C.create_string_buffer(struct.pack('<6I3Q',w,h,x,y,color,opacity,C.addressof(atlas),len(mask),0));rec=C.create_string_buffer(record)
        assert ras(dst,w*h,d,48,rec,len(gs))==pen and list(dst)==pixels,(st,opacity)
    counts['native_raster_pixel_cases']=200
    n=0
    for cp in sorted(set(info['fallback_scalars'])|{ord(k[1]) for k in aliases}):
        ks=[cp] if cp<128 else [0x1000000|cp]+([cp] if cp<=255 else [])
        for k in ks:
            raw=chr(cp).encode();expected=6|(len(raw)<<16)|(int.from_bytes(raw,'little')<<32)
            assert key(k,0)==expected and key(k,1)==expected
            for mod in (8,32,64,128):assert key(k,mod)==0
            if not (cp<128 and chr(cp).lower() in 'acxv'):assert key(k,4)==0
            n+=7
    counts['keysym_cases']=n
    o.close();return counts
if __name__=='__main__':
    r=main();print(json.dumps(r,indent=2),flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+'\n')
