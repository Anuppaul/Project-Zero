"""External differential tests for native IDs 290–292 and both static consumers."""
import ctypes as C, mmap, random, struct, subprocess as sp, sys, unicodedata
from pathlib import Path
import freetype,json

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'r30cp'),str(ROOT/'r30q')]
from mixed_oracle import Mixed
from build import records,pinned
from font_data import SUFFIXES,FONT,PIN
from font_asset import LATIN,PIN as LATIN_PIN

CAT='0dce7e4ff57297a77fa3fe83507d087e8cf2e08f1c91ef7350fe386ebd24a5a8'
PREVIEW='Project Zero    কর্ম সূর্য বাড়ি দৌড় প্রিয় স্বাস্থ্য সফটওয়্যার অ্যাপ'
P,Q=C.c_void_p,C.c_uint64
maps=[]
def native(raw):
    m=mmap.mmap(-1,len(raw),prot=3)
    m.write(raw)
    p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(raw)),5)==0
    maps.append(m)
    return C.CFUNCTYPE(C.c_int64,P,Q,P,Q,P,Q)(p)

def setup(cat):
    entries=records(pinned(cat,CAT))
    data={k:v[2] for k,v in entries.items()}
    assert len(data)==173 and list(data)[-3:]==[290,291,292]
    desc=(Q*4)()
    for p,i in [(0,177),(2,133)]:
        b=C.create_string_buffer(data[i])
        maps.append(b)
        desc[p],desc[p+1]=C.addressof(b),len(data[i])
    return data,desc,native(data[181]),native(data[290]),native(data[292])

def oracle(o,text):
    parts=text.split('\n')
    records=[]
    offset=0
    for i,s in enumerate(parts):
        records.extend((*g[:4],offset+g[4],offset+g[5]) for g in o.records(s))
        offset+=len(s.encode())
        if i+1<len(parts):
            records.append((0xffffffff,0,0,0,offset,offset+1))
            offset+=1
    return b''.join(struct.pack('<IiiiII',*g) for g in records)

def matrix(blob):
    # Independent enumeration from the shipping base directory, without the new layout code.
    roots=set()
    for k,_ in struct.iter_unpack('<II',blob[16:7048]):
        n=k>>24
        if n not in (1,2,3) or n==1 and k&255>=128:continue
        cp=[0x980+((k>>(i*7))&127) for i in range(n)]
        if all(0x995<=c<=0x9b9 or c in [0x9dc,0x9dd,0x9df,0x9f0,0x9f1] for c in cp):
            roots.add('্'.join(map(chr,cp)))
    assert len(roots)==349
    endings=tuple(dict.fromkeys((*SUFFIXES,*(v+mark for v in 'ািীুূৃৄেৈোৌৢৣ' for mark in 'ঁংঃ'))))
    assert len(endings)==57
    for base in sorted(roots):
        for reph in ('','র্'):
            for ya in ('','্য'):
                yield reph+base+ya,endings
    for base in [*'অআইঈউঊঋএঐওঔ','র\u200d']:
        yield base+'্য',endings

def pixels(mask,records,w,h,x,y,color,opacity,base):
    dst=[base]*(w*h)
    scale=lambda a: (abs(a)*32+500)//1000*(1 if a>=0 else -1)
    pen=0
    for gid,adv,dx,dy,lo,hi in struct.iter_unpack('<IiiiII',records):
        off,gw,gh,bx,by,size=struct.unpack_from('<IHHhhI',mask,16+16*gid)
        assert off and off+size<=len(mask) and size==gw*gh
        xx=x+scale(pen+dx)+bx
        yy=y-scale(dy)+by
        assert 0<=xx<=w-gw and 0<=yy<=h-gh
        for j,v in enumerate(mask[off:off+size]):
            row,col=divmod(j,gw)
            k=(yy+row)*w+xx+col
            alpha=((v+(v>>7))*opacity)>>8
            dst[k]=sum((((dst[k]>>n&255)*(256-alpha)+(color>>n&255)*alpha)>>8)<<n for n in (0,8,16,24))
        pen+=adv
    return struct.pack('<%dI'%len(dst),*dst),pen

def verify_masks(mask):
    faces=[freetype.Face(p) for p in (str(FONT),str(LATIN))]
    for face in faces:face.set_pixel_sizes(0,32)
    ids=json.loads((ROOT/'r30cp/font.json').read_text())['original_font_gid']
    n=0
    for i in range(955):
        off,w,h,bx,by,size=struct.unpack_from('<IHHhhI',mask,16+16*i)
        if not off:continue
        face=faces[int(i>=679)]
        face.load_glyph(i if i<679 else ids[str(i)],freetype.FT_LOAD_RENDER)
        g=face.glyph
        b=g.bitmap
        raw=bytes(b.buffer)
        marks=[divmod(j,b.pitch) for j,v in enumerate(raw) if v]
        if not marks:assert w==h==size==0
        else:
            rows,cols=zip(*marks)
            l,t,r,d=min(cols),min(rows),max(cols)+1,max(rows)+1
            coverage=b''.join(raw[j*b.pitch+l:j*b.pitch+r] for j in range(t,d))
            assert (r-l,d-t,g.bitmap_left+l,t-g.bitmap_top)==(w,h,bx,by),i
            assert coverage==mask[off:off+size],i
        n+=1
    assert n==842
    print('PASS FreeType',freetype.version(),n,'direct glyph masks and bearings including zero-ink entries')

def main(cat,apps,preview):
    data,d,old,doc,ink=setup(cat)
    pinned(FONT,PIN);pinned(LATIN,LATIN_PIN)
    o=Mixed()
    mask=data[291]
    atlas=C.create_string_buffer(mask)
    verify_masks(mask)
    fresh=set()
    for i in range(955):
        k=16+i*16
        if data[178][k:k+16]!=mask[k:k+16]:
            assert not any(data[178][k:k+16])
            fresh.add(i)
    assert len(fresh)==30 and mask[15296:len(data[178])]==data[178][15296:]
    seen={}
    guard=b'!'*16
    def check(s):
        raw=s.encode()
        ref=oracle(o,s)
        n=len(ref)//24
        buf=C.create_string_buffer(guard+b'?'*len(ref)+guard)
        out=C.byref(buf,16) if n else None
        assert doc(raw,len(raw),d,32,None,0)==n,(s,n)
        value=doc(raw,len(raw),d,32,out,n)
        assert value==n and buf.raw[:-1]==guard+ref+guard,(s,n,value,buf.raw[16:-17].hex(),ref.hex())
        return ref
    n=nfd=0
    for root,endings in matrix(data[177]):
        for suf in endings:
            for ctx in ('','ক'):
                s=ctx+root+suf
                for t in dict.fromkeys([s,unicodedata.normalize('NFD',s)]):
                    ref=check(t)
                    n+=1;nfd+=int(s!=t)
                    for g in struct.iter_unpack('<IiiiII',ref):
                        if g[0] in fresh:seen.setdefault(g[0],t)
    print('PASS HarfBuzz',o.b.version,'Bengali matrix',n,'including',nfd,'extra NFD cases, 349 bases, 57 endings, exact records and byte spans')
    assert set(seen)==fresh,(fresh-set(seen))
    roots=list(dict.fromkeys(root for root,_ in matrix(data[177]) if not root.startswith('র্') and not root.endswith('্য')))+list('অআইঈউঊঋঌএঐওঔৎৠৡ')
    left=['সং','কিং','শং','ঙ','এ','ঋ','ঌ','ও','ৎ','ৠ','ৡ','শু','ঞ','ঙুঁ','ঙিঁ','র্ঙ','ঞ্ঝু','ঙ্বু','ণ্ড্রু','ঞঁ','এঁ','ঙ্রূ','ওং']
    for a in left:
        for b in roots:check(a+b)
    print('PASS Bengali advance and attachment comparisons',len(left)*len(roots))
    chars=list(map(chr,o.info['fallback_scalars']))
    aliases=list(o.info['canonical_pairs'])
    for a in chars:
        for b in chars:check(a+b)
    for a in chars+aliases:
        for b in ['কর্ম','বাড়ি','সূর্য','কিংবা','অ্যাপ']:
            check(a+b);check(b+a)
    print('PASS Latin pairs',len(chars)**2,'cross-font contexts',10*(len(chars)+len(aliases)))
    def invoke(name,raw,success=True):
        p=sp.run([apps/name],input=raw,capture_output=True,timeout=4)
        assert p.returncode==int(not success) and not p.stderr and (success or not p.stdout),(name,raw[:80],p.returncode)
        return p.stdout
    rng=random.Random(30290)
    words='প্রিয় বাড়ি দৌড় অর্থ কর্ম সূর্য সফটওয়্যার অ্যাপ্লিকেশন স্বাস্থ্য বিশ্ববিদ্যালয় ব্যবহার হ্যাঁ কিংবা প্রোগ্রামিং র‍্য ইংরেজি বাংলাদেশ কর্মক্ষেত্র প্রোগ্রাম কলকাতা Project AVATAR Zero English Café Café'.split()
    texts=[PREVIEW,*words,'','AV\nকিংবা\n\nদৌড়','A'*1024,'é'*512,'কিঁ','কুঁ','ক্যাঁ','র‍্যি','র্ক্যী']
    for i in range(1000):
        t=' '.join(rng.choices(words+['\n'],k=rng.randrange(1,20)))
        check(t)
        if i<100:texts.append(t)
    for t in texts:assert invoke('text-shape',t.encode())==check(t)
    print('PASS 1000 mixed documents and',len(texts),'exact static text-shape runs')
    for raw in [b'\xff',b'\xf0\x80\x80\x80',b'\xed\xa0\x80',b'A'*1025,b'\0','😀'.encode(),'ক্খ'.encode(),'\u09bf'.encode(),('ক'+'ঁ'*22).encode(),b'\x80']:
        out=C.create_string_buffer(b'?'*1024)
        assert doc(raw,len(raw),d,32,out,42)<0 and out.raw[:-1]==b'?'*1024,raw
        for name in ('text-shape','text-ink'):invoke(name,raw,False)
    for t in ['কর্ম','বাড়ি','কিংবা','সূর্য','স্বাস্থ্য','হ্যাঁ','সফটওয়্যার','অ্যাপ','দৌড়','র‍্য']:
        raw=t.encode()
        assert old(raw,len(raw),d,32,None,0)==-95,t
        ref=check(t)
        buf=C.create_string_buffer(b'?'*len(ref))
        assert doc(raw,len(raw),d,32,buf,len(ref)//24-1)==-28
        assert doc(raw,len(raw),d,31,buf,len(ref)//24)==-22
        assert buf.raw[:-1]==b'?'*len(ref)
    print('PASS 10 old refusals now exact, 20 capacity/descriptor refusals, 10 invalid documents, 20 ELF refusals')
    tests=list(seen.values())+[rng.choice(words) for _ in range(120)]
    for i,t in enumerate(tests):
        ref=check(t)
        w,h=384,96
        opacity=rng.randrange(257)
        color=0x1d3b42
        wanted,pen=pixels(mask,ref,w,h,32,60,color,opacity,0xfbf6ed)
        dst=C.create_string_buffer(guard+bytes.fromhex('edf6fb00')*(w*h)+guard)
        desc=struct.pack('<6I3Q',w,h,32,60,color,opacity,C.addressof(atlas),len(mask),0)
        before=dst.raw
        for bad in [desc[:24]+struct.pack('<3Q',C.addressof(atlas),len(mask)-1,0),desc[:8]+struct.pack('<I',w)+desc[12:]]:
            assert ink(C.byref(dst,16),w*h,bad,48,ref,len(ref)//24)<0 and dst.raw==before
        assert ink(C.byref(dst,16),w*h,desc,48,ref,len(ref)//24)==pen,(i,t)
        assert dst.raw[:-1]==guard+wanted+guard,t
    for t in [PREVIEW,'',*words,*seen.values()]:
        bmp=invoke('text-ink',t.encode())
        assert bmp[:2]==b'BM' and struct.unpack_from('<ii',bmp,18)==(960,-96)
        assert bmp[54:]==pixels(mask,check(t),960,96,32,60,0x1d3b42,256,0xfbf6ed)[0],t
        if t==PREVIEW:
            png=sp.check_output(['ffmpeg','-v','error','-i','pipe:0','-frames:v','1','-threads','1','-f','image2pipe','-vcodec','png','pipe:1'],input=bmp,timeout=6)
            preview.write_bytes(png)
    for t in ['line\nline','W'*100]:invoke('text-ink',t.encode(),False)
    print('PASS',len(tests),'native raster comparisons, all 30 new slots,',len(words)+32,'exact BMP payloads and clipping/extent refusals')
    o.close()
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
