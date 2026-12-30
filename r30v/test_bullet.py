"""Independent native 298/299/300 and 293/295/297 interoperability tests."""
from pathlib import Path
import ctypes as C, struct, sys, random,time,statistics
import freetype
from PIL import ImageFont
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'r30t'),str(HERE)]
from test_display import state,expect
from test_text import setup,native,Mixed,P,Q,oracle,pixels,verify_masks
from test_viewport import oracle as viewport_oracle
from font_asset import LATIN
from bullet import shape,atlas,raster

def main():
    entries,desc,_,old_doc,old_raster=setup(ROOT/'r30s/expanded.pzc')
    oldmask=entries[291];mask=(HERE/'299.bin').read_bytes()
    # Exact unchanged entries and payload; every retained record verified against
    # prior independent FreeType glyph source, with only the atlas offsets relocated.
    assert mask==atlas(oldmask)
    assert mask[15312:15312+len(oldmask)-15296]==oldmask[15296:]
    for i in range(955):
        off,w,h,bx,by,n=struct.unpack_from('<IHHhhI',oldmask,16+i*16)
        assert struct.unpack_from('<IHHhhI',mask,16+i*16)==(off+16 if off else 0,w,h,bx,by,n)
    verify_masks(oldmask)
    # Independent Pillow uses Unicode cmap and BASIC FreeType face, rather than
    # explicit glyph index selected by the builder. The actual coverage must match.
    f=ImageFont.truetype(str(LATIN),32,layout_engine=ImageFont.Layout.BASIC)
    image,xy=f.getmask2('•',mode='L',anchor='ls');l,t,r,b=image.getbbox()
    want=bytes(image)[0:0]
    for y in range(t,b):want+=bytes(image)[y*image.size[0]+l:y*image.size[0]+r]
    off,w,h,bx,by,n=struct.unpack_from('<IHHhhI',mask,16+955*16)
    assert (w,h,bx,by,n)==(r-l,b-t,xy[0]+l,xy[1]+t,w*h)
    assert mask[off:off+n]==want and off+n==len(mask)
    print('PASS all 955 original atlas entries/payload unchanged (842 original glyphs verified by FreeType); new slot955 exact Unicode-cmap Pillow coverage and bearings')
    docraw=(HERE/'298.bin').read_bytes();rr=(HERE/'300.bin').read_bytes()
    assert docraw==shape(entries[290]) and rr==raster(entries[292],len(mask))
    doc=native(docraw);ink=native(rr);o=Mixed();o.cp.add(0x2022);o.namespace[526]=955
    def call(f,raw):
        value=f(raw,len(raw),desc,32,None,0)
        assert value>=0,(raw,value)
        if not value:return b''
        b=C.create_string_buffer(b'Q'*(value*24+32),value*24+32)
        assert f(raw,len(raw),desc,32,C.byref(b,16),value)==value
        assert b.raw[:16]==b.raw[-16:]==b'Q'*16
        return b.raw[16:-16]
    def check(s):
        raw=s.encode();ref=oracle(o,s)
        assert call(doc,raw)==ref,repr(s)
        if '•' not in s:assert call(old_doc,raw)==ref
        return ref
    cases=['•','•••','Project Zero   •   বাংলা লেখা','A•V','é•A','•কর্ম','A\n•\nবাংলা']
    for x in map(chr,o.info['fallback_scalars']):
        cases.extend([x+'•','•'+x,'A'+x+'•V','A•'+x+'V'])
    for x in ['কর্ম','বাংলা','অ্যাপ','হ্যাঁ','কিংবা','সূর্য','বাড়ি','সফটওয়্যার','র্ক্যী','কিঁ','র‍্য','Café']:
        cases.extend(['•'+x,x+'•',x+'•'+x])
    rng=random.Random(30298);words=['বাংলা','অ্যাপ','কর্ম','প্রিয়','Hello','AV','•','é','\n','কিংবা']
    for _ in range(500):
        cases.append(' '.join(rng.choices(words,k=rng.randrange(1,18))))
    for s in cases:check(s)
    unchanged=['','Project Zero   বাংলা লেখা','AVATAR','é','A'*1024,'কিংবা\nবাংলা','Café']
    for _ in range(500):
        unchanged.append(' '.join(rng.choices([x for x in words if x!='•'],k=rng.randrange(1,14))))
    for s in unchanged:check(s)
    # Error path and transactional short capacity are still identical.
    for raw in [b'\0',b'\xff','😀'.encode(),'•\u0301'.encode(),('•'*343).encode()]:
        b=C.create_string_buffer(b'Q'*4096,4096)
        assert doc(raw,len(raw),desc,32,b,170)<0 and b.raw==b'Q'*4096
    raw='•'.encode();b=C.create_string_buffer(b'Q'*24,24)
    assert doc(raw,len(raw),desc,32,b,0)<0 and b.raw==b'Q'*24
    print('PASS',len(cases),'mixed/pair/adjacent exact HarfBuzz cases,',len(unchanged),'old/new byte-identical cases, six invalid/short-capacity atomic refusals')
    a=C.create_string_buffer(mask);w,h=960,96
    for s in cases[:90]:
        if '\n' in s:continue
        ref=check(s);opacity=rng.randrange(257)
        expected,adv=pixels(mask,ref,w,h,24,60,0x1d3b42,opacity,0xfbf6ed)
        dst=C.create_string_buffer(bytes.fromhex('edf6fb00')*(w*h),w*h*4)
        d=struct.pack('<6I3Q',w,h,24,60,0x1d3b42,opacity,C.addressof(a),len(mask),0)
        assert ink(dst,w*h,d,48,ref,len(ref)//24)==adv
        assert dst.raw==expected
    print('PASS direct raster exact pixel blends for all',sum('\n' not in s for s in cases[:90]),'bullet-bearing test strings')
    layout=native((HERE/'295.bin').read_bytes());paint=native((HERE/'297.bin').read_bytes())
    model=native((ROOT/'r30t/293.bin').read_bytes());editor=native(entries[288])
    cb=(Q*4)(C.cast(editor,P).value,C.cast(doc,P).value,C.addressof(desc),32)
    olda=C.create_string_buffer(oldmask)
    ncases=0
    for i,s in enumerate([*cases[:7],*cases[-100:],*unchanged[:4]]):
        if i%3==0:
            p='•';c=len(s.encode());source=state(s,c,0,p,len(p.encode()))
        else:source=state(s,0,len(s.encode()))
        v=expect(o,source);n=model(source,2068,cb,32,None,0);assert n==len(v)
        b=C.create_string_buffer(n);assert model(source,2068,cb,32,b,n)==n and b.raw==v
        ww=256;hh=192;cap=layout(v,len(v),ww-26,0,None,0);assert cap>0
        lay=C.create_string_buffer(cap);assert layout(v,len(v),ww-26,0,lay,cap)==cap
        _,_,lines,cl,cx,*_=struct.unpack_from('<8I',lay)
        scroll=0 if i%2 else lines-1
        for m,aa,rr in [(mask,a,ink)]+([(oldmask,olda,old_raster)] if '•'.encode() not in source else []):
            d=(ww,hh,12,42,0x15362a,0xf1f8f4,0xbcdde5,0x116c60,0x18362d,256,48,0,C.cast(rr,P).value,C.addressof(aa),len(m),0)
            packed=struct.pack('<12I4Q2Q2IQ2I',*d,C.addressof(lay),cap,scroll,0,C.cast(layout,P).value,cl,cx)
            want=viewport_oracle(m,v,lay.raw,d,scroll,cl,cx)
            out=C.create_string_buffer(b'Q'*(ww*hh*4),ww*hh*4)
            got=paint(v,len(v),packed,len(packed),out,ww*hh)
            if want is None:assert got<0 and out.raw==b'Q'*len(out)
            else:assert (out.raw,got)==want
            before=out.raw;bad=bytearray(packed);struct.pack_into('<Q',bad,64,447153 if len(m)==447073 else 447073)
            assert paint(v,len(v),bytes(bad),len(bad),out,ww*hh)<0 and out.raw==before
            ncases+=1
    print('PASS',ncases,'projected layout/viewport cases incl both exact atlas profiles, mixed-size rejection and independent pixel oracle')
if __name__=='__main__':main()
