"""External native replay for the R30-R grapheme, font and geometry components.

Run with /usr/bin/python3 -B r30s/test_fonts.py r30r/expanded.pzc [UCD_DIR].
Requires Unicode 15.1 source files, libharfbuzz and the two pinned Noto fonts
from r30cc/source and r30cp/source (or their Debian system copies). No builders.
"""
import ctypes as C
import itertools
import mmap
import platform
import struct
import sys
import unicodedata
from collections import Counter
from hashlib import sha256
from pathlib import Path

if not __debug__ or platform.machine() != 'x86_64' or sys.platform != 'linux':
    raise SystemExit('Run on Linux x86-64 with assertions enabled')
ROOT = Path(__file__).resolve().parents[1]
CAT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'r30r/expanded.pzc'
UCD = Path(sys.argv[2]) if len(sys.argv) > 2 else Path('/usr/share/unicode')
P, Q, I, U = C.c_void_p, C.c_uint64, C.c_int32, C.c_uint32
pack, unpack = struct.pack, struct.unpack_from
DATA = {133, 137, 140, 169, 170, 177, 178}
IDS = set(range(133,145)) | set(range(169,175)) | set(range(177,183))
SIG = {134:'pqq', 136:'pqqqpq', 142:'pqqpq', 143:'pqq', 144:'pqqq'}
GUARD = bytes(range(29))
calls, data, addr, maps = {}, {}, {}, []
success, refused = Counter(), Counter()


def pinned(path, digest):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == digest, path
    return raw


def load():
    raw = pinned(CAT, '91206a80e095ed5470e00e6614a7751cf58aa7bb8b9d2d546f16aae1ae199898')
    pos = 24+170*56
    assert unpack('<8s4I',raw) == (b'PZCAT01\0',1,170,len(raw)-pos,0)
    for k in range(170):
        i, v, n, align, kind, zero, digest = unpack('<6I32s', raw, 24+56*k)
        body = raw[pos:pos+n]
        pos += n
        if i not in IDS:
            continue
        assert (v,align,kind,zero) == (1,16,int(i in DATA),0)
        assert sha256(body).digest() == digest
        page = mmap.mmap(-1,n,flags=mmap.MAP_PRIVATE,prot=mmap.PROT_READ|mmap.PROT_WRITE)
        page.write(body)
        maps.append(page)
        a = C.addressof(C.c_char.from_buffer(page))
        assert C.CDLL(None).mprotect(P(a), Q(n), 1 if kind else 5) == 0
        if kind:
            data[i], addr[i] = body, (a,n)
        else:
            sig = [P if s=='p' else Q for s in SIG.get(i,'pqpqpq')]
            calls[i] = C.CFUNCTYPE(C.c_int64,*sig)(a)
    assert pos == len(raw) and data.keys()==DATA and calls.keys()==IDS-DATA


def check(i, expected, *args):
    got = calls[i](*args)
    assert got == expected, (i,got,expected)
    (refused if got<0 else success)[i] += 1


class Guarded:
    def __init__(self, initial):
        self.raw = C.create_string_buffer(GUARD+initial+GUARD)
        self.ptr = C.addressof(self.raw)+len(GUARD)
        self.len = len(initial)

    def read(self):
        buf = self.raw.raw
        assert buf[:len(GUARD)] == GUARD and buf[-1-len(GUARD):-1] == GUARD
        return buf[len(GUARD):-1-len(GUARD)]


def result(i, args, records, stride, query=True):
    assert len(records)%stride == 0
    n = len(records)//stride
    if query:
        check(i,n,*args,None,0)
    padding = b'\xa5'*(stride if not n else 0)
    out = Guarded(b'\xa5'*len(records)+padding)
    check(i,n,*args,out.ptr,n or 1)
    assert out.read()==records+padding, (i,args[0][:36])


def refusal(i, errno, args, n=4, stride=24):
    blank = b'\x8d'*(stride*n)
    out = Guarded(blank)
    check(i,errno,*args,out.ptr,n)
    assert out.read()==blank, i


def fields(path, digest):
    for line in pinned(UCD/path,digest).decode().splitlines():
        row = line.partition('#')[0].strip()
        if row:
            yield [v.strip() for v in row.split(';')]


def properties():
    props = bytearray(0x110000)
    names = 'Other CR LF Control Extend ZWJ Regional_Indicator Prepend SpacingMark L V T LV LVT'.split()
    incb = 'None Consonant Extend Linker'.split()
    for fn, digest in (
        ('auxiliary/GraphemeBreakProperty.txt','a7e52eee647e52dc210b8719b4d7037276f4b353810293d69377fc46374cec3f'),
        ('emoji/emoji-data.txt','d7aef489c8fe4c14f09ea5695200277c6b93ac82ac60845cdd2161b0d6835cc1'),
        ('DerivedCoreProperties.txt','f55d0db69123431a7317868725b1fcbf1eab6b265d756d1bd7f0f6d9f9ee108b')):
        for span, tag, *tail in fields(fn,digest):
            if tag in names:
                value = names.index(tag)
            elif tag=='Extended_Pictographic':
                value = 16
            elif tag=='InCB':
                value = incb.index(tail[0])<<5
            else:
                continue
            ends = [int(s,16) for s in span.split('..')]
            for cp in range(ends[0],ends[-1]+1):
                props[cp] |= value
    entries = [(cp,v) for cp,v in enumerate(props) if cp==0 or v!=props[cp-1]]
    assert data[133]==pack('<8sII',b'PZGRP151',1955,0)+b''.join(pack('<II',*x) for x in entries)
    for cp,v in enumerate(props):
        check(134,-22 if 0xd800<=cp<0xe000 else v,*addr[133],cp)
    check(134,-22,*addr[133],0x110000)
    check(134,-22,addr[133][0],addr[133][1]-1,0)


def edit(s, cursor, anchor, action, shift=0, insert='', clip='', expect=None, error=0):
    raw, payload, other = s.encode(), insert.encode(), clip.encode()
    before = pack('<4I16x1024s1024s',len(raw),cursor,anchor,len(other),raw,other)
    buf = Guarded(before)
    src = C.create_string_buffer(payload)
    desc = pack('<4Q',*addr[133],C.addressof(src) if payload else 0,len(payload))
    check(136,error,buf.ptr,len(before),action,shift,desc,32)
    after = buf.read()
    if error:
        assert before==after
    else:
        n,c,a,m = unpack('<4I',after)
        assert n<=1024 and m<=1024 and after[16:32]==bytes(16)
        got = after[32:32+n].decode(),c,a,after[1056:1056+m].decode()
        assert got==expect, (got,expect)


def boundaries():
    n = 0
    for row, in fields('auxiliary/GraphemeBreakTest.txt',
                       'ed9c5e92fd0911ccbeeb63c97cb19c519ea272ff1112ce843abd991582dd848f'):
        s, stops = '', []
        for token in row.split():
            if token=='÷':
                stops.append(len(s))
            elif token!='×':
                s += chr(int(token,16))
        raw = s.encode()
        pairs = b''.join(pack('<II',len(s[:k].encode()),k) for k in stops)
        result(135,(raw,len(raw),*addr[133]),pairs,8)
        for a,b in zip(stops,stops[1:]):
            edit(s,a,a,2,expect=(s,b,b,''))
            edit(s,b,b,1,1,expect=(s,a,b,''))
            edit(s,a,b,9,expect=(s,a,b,s[a:b]))
            if a+1<b:
                edit(s,a+1,a,1,error=-34)
        n += 1
    assert n==1187
    s = 'ক্ষি'
    edit(s,0,0,8,expect=('',0,0,''))
    edit(s,len(s),len(s),7,expect=('',0,0,''))
    edit('কষ',1,1,6,insert='্',expect=('ক্ষ',3,3,''))
    edit('Aক',0,2,10,expect=('',0,0,'Aক'))
    edit('A',1,1,11,clip=s,expect=('A'+s,1+len(s),1+len(s),s))
    edit('ক',0,0,2,2,error=-22)
    edit('A'*1024,0,0,6,insert='B',error=-28)
    result(135,(b'',0,*addr[133]),bytes(8),8)
    result(135,(b'a'*65536,65536,*addr[133]),b''.join(pack('<II',i,i) for i in range(65537)),8)
    refusal(135,-84,(b'\xf0\x9f',2,*addr[133]),stride=8)
    refusal(135,-28,(b'abc',3,*addr[133]),2,8)
    refusal(135,-22,(b'abc',3,addr[133][0],1),stride=8)
    print('Unicode 15.1 grapheme lookups',0x110000,'official vectors',n)


class HB:
    """Independent oracle. No shaping or segmentation routine from the SDK."""
    def __init__(self,folder,name,digest,latin):
        path = ROOT/folder/'source'/name
        if not path.exists():
            path = Path('/usr/share/fonts/truetype/noto')/name
        pinned(path,digest)
        self.lib = C.CDLL('libharfbuzz.so.0')

        def fn(name, ret, *params):
            method = getattr(self.lib,'hb_'+name)
            method.restype, method.argtypes = ret, params
            return method

        self.blob = fn('blob_create_from_file_or_fail',P,C.c_char_p)(bytes(path))
        assert self.blob
        self.face = fn('face_create',P,P,U)(self.blob,0)
        self.font = fn('font_create',P,P)(self.face)
        fn('ot_font_set_funcs',None,P)(self.font)
        fn('font_set_scale',None,P,I,I)(self.font,1000,1000)
        self.buf = fn('buffer_create',P)()
        self.clear = fn('buffer_reset',None,P)
        self.add = fn('buffer_add_utf8',None,P,C.c_char_p,I,U,I)
        self.direction = fn('buffer_set_direction',None,P,U)
        self.script = fn('buffer_set_script',None,P,U)
        self.lang = fn('buffer_set_language',None,P,P)
        self.script_id = int.from_bytes(b'Latn' if latin else b'Beng','big')
        self.lang_id = fn('language_from_string',P,C.c_char_p,I)(b'en' if latin else b'bn',2)
        self.shape = fn('shape',None,P,P,P,U)
        self.info = fn('buffer_get_glyph_infos',C.POINTER(U),P,P)
        self.pos = fn('buffer_get_glyph_positions',C.POINTER(I),P,P)
        self.features = (U*8)(int.from_bytes(b'liga','big'),0,0,0xffffffff,
                              int.from_bytes(b'clig','big'),0,0,0xffffffff)
        self.latin = latin
        self.namespace = {}
        self.close_funcs = [fn(x+'_destroy',None,P) for x in ('buffer','font','face','blob')]
        self.version = fn('version_string',C.c_char_p)().decode()

    def close(self):
        for fn,v in zip(self.close_funcs,(self.buf,self.font,self.face,self.blob)):
            fn(v)

    def run(self,s):
        b = s.encode()
        self.clear(self.buf)
        self.add(self.buf,b,len(b),0,len(b))
        self.direction(self.buf,4)
        self.script(self.buf,self.script_id)
        self.lang(self.buf,self.lang_id)
        self.shape(self.font,self.buf,self.features,2 if self.latin else 0)
        n = U()
        ids = self.info(self.buf,C.byref(n))
        pos = self.pos(self.buf,None)
        offsets = sorted({ids[5*j+2] for j in range(n.value)})
        ends = dict(zip(offsets,offsets[1:]+[len(b)]))
        out = []
        for j in range(0,n.value*5,5):
            gid, a = ids[j], ids[j+2]
            assert gid
            out.append((self.namespace.get(gid,gid),pos[j],pos[j+2],pos[j+3],a,ends[a]))
        return out


def base_text(key):
    tag, item = key>>24, key&0xffffff
    if tag==1 and item>=128:
        return ' ।॥'[item-128]
    if tag==4:
        return chr(item)
    if tag==5:
        return chr(item>>12)+chr(item&4095)
    assert 1<=tag<=3
    return '্'.join(chr(0x980+((item>>(i*7))&127)) for i in range(tag))


def parse_shape(k):
    blob = data[k]
    header, nb, nr = unpack('<8sII',blob)
    assert (header,nb,nr)=={137:(b'PZBNG001',379,10780),169:(b'PZBNG002',442,10906),
                            177:(b'PZBNG003',879,11458)}[k]
    base = list(struct.iter_unpack('<II',blob[16:16+8*nb]))
    assert [a for a,b in base]==sorted({a for a,b in base})
    keys = {}
    i = 16+8*nb
    for _ in range(nr):
        key,n,z = unpack('<IHH',blob,i)
        assert key not in keys and 1<=n<=3 and z==0 and blob[i+8+8*n:i+32]==bytes(24-8*n)
        keys[key] = [unpack('<Hhhh',blob,i+8+8*j) for j in range(n)]
        i += 32
    assert list(keys)==sorted(keys) and len(blob)-i==(3392*4 if k==177 else 0)
    return {base_text(a):b for a,b in base},keys


def units(k,unit,bases,keys,bn,latin):
    tested = set()
    cases = 0
    by_gid = {}
    for key in keys:
        by_gid.setdefault(key>>8,[]).append(key)
    for base,gid in bases.items():
        for key in by_gid[gid]:
            suffix = (key>>1)&127
            s = base+('াং' if suffix==127 else chr(0x980+suffix) if suffix else '')
            initial = key&1
            if gid>=679:
                shaped = latin.run(s)
            else:
                shaped = bn.run(s) if initial else bn.run('ক'+s)[1:]
            expected = [x[:4] for x in shaped]
            assert expected==keys[key], (unit,key,s,initial,expected,keys[key])
            b = s.encode()
            result(unit,(b,len(b),addr[k][0],initial),b''.join(pack('<Iiii',*t) for t in expected),16,False)
            tested.add(key)
            cases += 1
    assert tested==keys.keys()
    for s,flag,error in ((b'\xff',1,-84),(b'\x01',1,-95),('ক'.encode(),2,-22)):
        refusal(unit,error,(s,len(s),addr[k][0],flag),3,16)
    marked = 'কি'.encode()
    check(unit,2,marked,len(marked),addr[k][0],1,None,0)
    refusal(unit,-28,(marked,len(marked),addr[k][0],1),1,16)
    print('ID',unit,'HarfBuzz initial/medial cases',cases,'distinct recipe keys',len(tested))


def full_shape(text,bn,latin,letters):
    out = []
    pos = 0
    for line in text.split('\n'):
        if pos:
            out.append((0xffffffff,0,0,0,pos-1,pos))
        for use_latin,chars in itertools.groupby(line,lambda c:c in letters or 0x300<=ord(c)<=0x36f):
            s = ''.join(chars)
            for gid,adv,x,y,a,b in (latin if use_latin else bn).run(s):
                out.append((gid,adv,x,y,a+pos,b+pos))
            pos += len(s.encode())
        pos += 1
    return out


def binary(records):
    return b''.join(pack('<IiiiII',*r) for r in records)


def kern_pairs(letters,latin):
    desc = pack('<4Q',*addr[177],*addr[133])
    n = 0
    alone = {c:latin.run(c)[0][1] for c in letters}
    for l,r in itertools.product(letters,repeat=2):
        raw = (l+r).encode()
        expected = latin.run(l+r)
        n += expected[0][1]!=alone[l]
        result(180,(raw,len(raw),desc,32),binary(expected),24,False)
    assert n==3392
    print('ID 180 Latin pairs',len(letters)**2,'nonzero adjustments',n)


def geometry(records,n):
    stops, pending, pen = [(0,0)], None, 0
    for _,adv,_,_,a,b in records:
        if pending is not None and pending!=a:
            stops.append((a,(pen*32+500)//1000))
        pen += adv
        pending = a
    if records:
        stops.append((n,(pen*32+500)//1000))
    pairs = b''.join(pack('<II',*t) for t in stops)
    result(142,(binary(records),len(records),n),pairs,8)
    for x in range(-1,stops[-1][1]+2):
        nearest = 0 if x<0 else min(stops,key=lambda t:(abs(t[1]-x),-t[0]))[0]
        check(143,nearest,pairs,len(stops),x)
    for (a,x),(b,y) in itertools.product(stops,repeat=2):
        check(144,min(x,y)|(max(x,y)<<32),pairs,len(stops),a,b)
    check(144,-34,pairs,len(stops),0,n+1)


def visual():
    # Synthetic metadata exercises ties and repeated x positions.
    for width in (0,1,16,31,125,250,4096):
        geometry([(20,w,0,0,i,i+1) for i,w in enumerate([width,0,0,width,62,width])],6)
    row = (20,500,0,0,0,3)
    refusal(142,-28,(binary([row]),1,3),1,8)
    for bad,n in [([row]*4,3),([row],4),([(679,0,0,0,0,3)],3),([(20,1,0,0,1,2)],2)]:
        refusal(142,-22,(binary(bad),len(bad),n),5,8)
    for values in [(1,0,3,5),(0,0,0,1),(0,0,1025,5),(0,0,3,402654)]:
        pairs = pack('<4I',*values)
        check(143,-22,pairs,2,1)
        check(144,-22,pairs,2,0,3)


def raster(atlas,i,records,alpha,width=128,bad=0):
    # Compare all pixels with an A8 blend over pinned masks and RGBX quartets.
    blob = data[atlas]
    count = unpack('<I',blob,8)[0]
    assert blob[:16]==pack('<8sII',b'PZBMA032',955 if atlas==178 else 679,32)
    height = 96
    raw = b'\x72\x97\xd2\x00'*(width*height)
    buf = Guarded(raw)
    x,y = (0,0) if bad==-28 else (48,64)
    ink = b'\xff\x44\x00\x00'
    desc = pack('<6I3Q',width,height,x,y,int.from_bytes(ink,'little'),alpha,*addr[atlas],0)
    check(i,bad or sum(r[1] for r in records),buf.ptr,width*height,desc,48,binary(records),len(records))
    if bad:
        assert buf.read()==raw
        return
    out = bytearray(raw)
    pen = 0
    for gid,adv,dx,dy,_,_ in records:
        assert gid<count
        off,w,h,bx,by,size = unpack('<IHHhhI',blob,16+gid*16)
        assert 16+16*count<=off<=len(blob)-size and w*h==size
        left = x+bx+((pen+dx)*32+500)//1000
        top = y+by-(dy*32+500)//1000
        assert 0<=left<=width-w and 0<=top<=height-h
        pen += adv
        for j,t in enumerate(blob[off:off+size]):
            weight = ((t+(t>>7))*alpha)>>8
            index = ((top+j//w)*width+left+j%w)*4
            for channel,c in enumerate(ink):
                v = out[index+channel]
                out[index+channel] = (v*(256-weight)+c*weight)//256
    assert buf.read()==out, (i,records[:1],alpha)


def glyph_masks(atlas,i):
    n = unpack('<I',data[atlas],8)[0]
    used = 0
    for gid in range(n):
        off = unpack('<I',data[atlas],16+16*gid)[0]
        used += bool(off)
        raster(atlas,i,[(gid,777,0,0,0,1)],256,bad=0 if off else -22)
    assert used=={140:473,170:536,178:812}[atlas]
    raster(atlas,i,[(20,500,0,0,0,1),(n,500,0,0,1,2)],256,bad=-22)
    raster(atlas,i,[(20,500,0,0,0,1)],256,bad=-28)
    raster(atlas,i,[(20,500,0,0,0,1)],257,bad=-22)
    print('ID',i,'atlas slots',n,'used',used,'absent',n-used)


def runs(k,run,doc,atlas,rend,bn,latin,letters):
    desc = pack('<4Q',*addr[k],*addr[133])
    lines = ['','ক','কি','রক্ত','ভাষা','ক্ষি বাংলা।','১২৩ ৪৫৬','আমার','মা','কি কি']
    if k>=169:
        lines += ['১২,৩৪৫.৬৭ ₹ 10','(বাংলা!)','… “ভাষা”','কি? কি!']
    if k==177:
        lines += ['AVATAR To','e\u0301lan Café','AV বাংলা কি','ক্ষি Zero $1.25','AVকVA']
    for s in lines:
        b = s.encode()
        shaped = full_shape(s,bn,latin,letters)
        result(run,(b,len(b),desc,32),binary(shaped),24)
        if run==139:
            geometry(shaped,len(b))
        if shaped:
            for opacity in (0,127,256):
                raster(atlas,rend,shaped,opacity,width=640)
    if doc:
        for s in ('','\n','\n\n','\n'.join(lines)+'\n',lines[-1]+'\n\n'+lines[1],'\n'*1024):
            b = s.encode()
            result(doc,(b,len(b),desc,32),binary(full_shape(s,bn,latin,letters)),24)
    for j in ([run,doc] if doc else [run]):
        for raw,error in [(b'\x01',-95),(b'\xc0\xaf',-84),(b' '*1025,-22)]:
            refusal(j,error,(raw,len(raw),desc,32))
        refusal(j,-95,('কিংবা'.encode(),len('কিংবা'.encode()),desc,32))
        refusal(j,-22,(b' ',1,desc,31))
        refusal(j,-28,(b'  ',2,desc,32),1)
    refusal(run,-95,(b'\n',1,desc,32))
    glyph_masks(atlas,rend)


def language():
    bn = HB('r30cc','NotoSansBengali-Regular.ttf',
            '9bb35b3547829ecc42041b6017e87fd4c5f1da1edcd00f59171777050f346018',False)
    latin = HB('r30cp','NotoSans-Regular.ttf',
               '89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d',True)
    print('HarfBuzz',bn.version)
    try:
        primary = set(parse_shape(169)[0])
        letters = [chr(cp) for cp in range(0x21,0x180) if chr(cp) not in primary
                   and (cp<=0x7e or cp>=0xa0 and (unicodedata.category(chr(cp))[0]=='L'
                        or cp<=0xff and unicodedata.category(chr(cp))[0] in 'PNS'))]
        assert len(letters)==276
        original = sorted({latin.run(c)[0][0] for c in letters})
        assert len(original)==276
        latin.namespace = {gid:679+i for i,gid in enumerate(original)}
        for k,unit in [(137,138),(169,171),(177,179)]:
            bases,keys = parse_shape(k)
            units(k,unit,bases,keys,bn,latin)
        kern_pairs(letters,latin)
        visual()
        for ids in [(137,139,None,140,141),(169,172,173,170,174),(177,180,181,178,182)]:
            runs(*ids,bn,latin,set(letters))
    finally:
        bn.close()
        latin.close()


if __name__=='__main__':
    load()
    properties()
    boundaries()
    language()
    assert success.keys()==refused.keys()==IDS-DATA
    print('Read-only assets',sorted(DATA))
    print('Native ID, successes, expected refusals',[(i,success[i],refused[i]) for i in sorted(success)])
    print('Passed',sum(success.values()),'successful and',sum(refused.values()),'refused calls')
