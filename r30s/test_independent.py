"""Independent checks on ID 290. Uses test_fonts.py's external oracle."""
from test_fonts import *
import subprocess
import random

def load_doc():
    load()
    raw = pinned(ROOT/'r30s/expanded.pzc','0dce7e4ff57297a77fa3fe83507d087e8cf2e08f1c91ef7350fe386ebd24a5a8')
    pinned(ROOT/'r30s/text-shape','4a49dc641e9230f18b105f55cbfaf01f26497086a017370cd12e45b2754e4cfd')
    pos = 24+173*56
    for k in range(173):
        i, v, n, align, kind, zero, digest = unpack('<6I32s', raw, 24+56*k)
        body = raw[pos:pos+n]
        pos += n
        if i in DATA:
            assert body==data[i]
        if i==290:
            assert sha256(body).digest()==digest and kind==0
            m=mmap.mmap(-1,n,flags=mmap.MAP_PRIVATE,prot=3)
            m.write(body); maps.append(m)
            a=C.addressof(C.c_char.from_buffer(m))
            assert C.CDLL(None).mprotect(P(a),Q(n),5)==0
            calls[i]=C.CFUNCTYPE(C.c_int64,P,Q,P,Q,P,Q)(a)
    assert pos==len(raw)
    return pack('<4Q',*addr[177],*addr[133])


def init():
    global bn,latin,letters,desc
    desc=load_doc()
    bn = HB('r30cc','NotoSansBengali-Regular.ttf',
            '9bb35b3547829ecc42041b6017e87fd4c5f1da1edcd00f59171777050f346018',False)
    latin = HB('r30cp','NotoSans-Regular.ttf',
               '89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d',True)
    letters={s for s,g in parse_shape(177)[0].items() if g>=679 and len(s)==1}
    original=sorted({latin.run(c)[0][0] for c in letters})
    latin.namespace={gid:679+i for i,gid in enumerate(original)}


def probe(t,cli=False):
    b=t.encode()
    records=full_shape(t,bn,latin,letters)
    ref=binary(records)
    buf=Guarded(b'\x5a'*(24*3072))
    got=calls[290](b,len(b),desc,32,buf.ptr,3072)
    raw=buf.read()
    assert raw[24*max(got,0):]==b'\x5a'*(24*(3072-max(got,0)))
    if cli:
        p=subprocess.run([ROOT/'r30s/text-shape'],input=b,capture_output=True,timeout=2)
        assert p.returncode==int(got<0) and not p.stderr and p.stdout==raw[:24*max(got,0)],t
    if got<0:return 'refused'
    if raw[:24*got]==ref:return 'matched'
    return 'mismatch'


if __name__=='__main__':
    init()
    words='দৃষ্টি দৃষ্টান্ত বিশ্ব বিদ্যালয় শব্দ স্বপ্ন বিদ্যুৎ কৃষ্ণ কৃষি গ্রাম নিয়ে চন্দ্র অভিনন্দন বাংলা নমস্কার ট্রেন প্রিয় উজ্জ্বল লক্ষ্মী শক্তি যুক্তাক্ষর পরিস্থিতি আইকন সূর্যকিরণ সম্মুখীন রাস্তায় ব্যবহারকারীদের কুর্সি সংগীত মেঘে ছড়া ধর্ম রোদ্দুর সূর্যোদয় বিমর্ষ গৃহস্থ হাতি রাত্রি চাঁদ স্বাধীনতা শ্রদ্ধা কেউ কোথাও কলকাতা প্রকৃতি ভবিষ্যৎ ঔষধ প্রতীক্ষা পঁয়ত্রিশ উদ্যোক্তা ত্রিশ শুক্রবার মার্চ পড়েছি পড়বো লেখালেখি প্রথম সুখবর স্বাস্থ্যকর্মী নির্ভরযোগ্য ব্যাকরণ অঙ্কুর অঙ্গন স্কুল বৃষ্টি মূল্য দেয়াল খেলা নির্মাণ জন্মগ্রহণ লক্ষ্য বদলাচ্ছে গড়ছি অর্চনা দার্জিলিং'.split()
    for group in [words,[unicodedata.normalize('NFD',w) for w in words]]:
        out=Counter()
        for w in group:
            v=probe('Toé# '+w+'\nকর্ম '+w+' AV',True);out[v]+=1
            if v!='matched':print(v,repr(w))
        assert out=={"matched":75}
        print("PASS independent bilingual word and CLI comparisons",out)
    rng=random.Random(59342)
    roots=[s for s,g in parse_shape(177)[0].items() if 0x995<=ord(s[0])<=0x9b9]
    outcomes=Counter()
    for i in range(3000):
        s=''.join(rng.choice(['','র্'])+rng.choice(roots)+rng.choice(['','্য'])+rng.choice('ািীুূৃৄেৈোৌৢৣ')+rng.choice(['','ঁ','ং','ঃ']) for _ in range(3))
        v=probe(s,i<50)
        outcomes[v]+=1
        if v!='matched' and outcomes[v]<=8:print(v,s)
    assert outcomes=={"matched":3000}
    print("PASS independent triple-cluster comparisons",outcomes)

    src=mmap.mmap(-1,8192,prot=3); dst=mmap.mmap(-1,8192*10,prot=3)
    a=C.addressof(C.c_char.from_buffer(src)); z=C.addressof(C.c_char.from_buffer(dst))
    for p in [a+4096,z+8192*10-4096]:
     assert C.CDLL(None).mprotect(P(p),Q(4096),0)==0
    n=bad=0
    for s in ['A'*1024,'\n'*1024,'é'*512,'ক'*341+'A','অ্','অ্য','অ্যৌ','র‍্যীঁ','ড়্যুঁ','ঢ়্যৌঁ','এ্যাং','ক'+'ঁ'*340]:
     b=s.encode()
     for i in range(len(b)+1):
      p=a+4096-i
      C.memmove(p,b,i)
      assert C.CDLL(None).mprotect(P(a),Q(4096),1)==0
      q=calls[290](p,i,desc,32,None,0)
      cap=max(q,1)
      o=z+8192*10-4096-cap*24
      C.memset(o,0x4a,cap*24)
      r=calls[290](p,i,desc,32,o,cap)
      assert r==q
      if q<0:
       assert C.string_at(o,cap*24)==b'J'*cap*24
       bad+=1
      assert C.CDLL(None).mprotect(P(a),Q(4096),3)==0
      n+=1
    print('guarded prefix pairs',n,'refused',bad)
    for k in (1,3,5):
     for x in (-1,2**63,2**32+32):
      t=[b'a',1,desc,32,z,1];t[k]=x
      assert calls[290](*t)==-22
    print('oversize arguments rejected',9)
    assert calls[290](None,0,desc,32,None,0)==0
    bn.close();latin.close()
