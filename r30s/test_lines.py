#!/usr/bin/env python3
"""Offline checks for the historical text/layout IDs 145–168, 175–176, 183–185.
Usage: python3 -B test_lines.py CATALOG [RESULT_JSON [LINE_BREAK_TEST]]
LINE_BREAK_TEST defaults to the repository's r30ch/ucd/line-break-test.txt.
Python is only the external verifier. No compilation, assembly or network.
"""
import collections, ctypes as C, hashlib, json, mmap, random, struct, sys, time
from pathlib import Path

if not __debug__ or not 2 <= len(sys.argv) <= 4:
    raise SystemExit('usage: test_lines.py CATALOG [RESULT_JSON [LINE_BREAK_TEST]]; assertions required')
raw = Path(sys.argv[1]).read_bytes()
SHA = '91206a80e095ed5470e00e6614a7751cf58aa7bb8b9d2d546f16aae1ae199898'
assert hashlib.sha256(raw).hexdigest() == SHA
magic, v, n, length, reserved = struct.unpack_from('<8s4I', raw)
pos = 24 + 56*n
assert (magic, v, n, length, reserved) == (b'PZCAT01\0', 1, 170, len(raw)-pos, 0)
rows = {}
for i in range(n):
    k, v, size, align, mode, reserved, digest = struct.unpack_from('<6I32s', raw, 24+i*56)
    block = raw[pos:pos+size]
    pos += size
    assert k not in rows and v == 1 and 0 < size == len(block) and mode in (0,1)
    assert align > 0 and not align & (align-1) and not reserved
    assert hashlib.sha256(block).digest() == digest
    rows[k] = (block, mode, digest.hex())
assert pos == len(raw)
wanted = {*range(145,169),175,176,183,184,185}
assets = {154,161}
calls, checks = collections.Counter(), collections.Counter()
P, Q, S = C.c_void_p, C.c_uint64, C.c_int64
lib = C.CDLL(None)
lib.mprotect.argtypes = [P, C.c_size_t, C.c_int]
lib.mprotect.restype = C.c_int
keep = []
def sealed(k, mode):
    b, actual, _ = rows[k]
    assert actual == mode
    m = mmap.mmap(-1, len(b), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    m.write(b)
    ptr = C.addressof(C.c_char.from_buffer(m))
    assert lib.mprotect(ptr, len(b), mmap.PROT_READ | (0 if mode else mmap.PROT_EXEC)) == 0
    keep.append(m)
    return ptr, len(b)

def native(k, ret, *args):
    f = C.CFUNCTYPE(ret, *args)(sealed(k,0)[0])
    def invoke(*a):
        calls[k] += 1
        return f(*a)
    return invoke

def ck(k, ok, detail=None):
    assert ok, (k, detail)
    checks[k] += 1

def buf(data):
    return C.create_string_buffer(data, max(1,len(data)))

data = {k:sealed(k,1) for k in [133,137,154,161,169,177]}
classes = ('AL HL NU ID CM ZWJ SP ZW WJ GL BK CR LF NL RI EB EM AI AK AP AS B2 '
           'BA BB CB CJ CL CP EX H2 H3 HY IN IS JL JT JV NS OP PO PR QU SA SG SY VF VI XX').split()
tables = {}
def test_properties():
    for asset, k, magic, count, mask in [(154,155,b'PZLB151\0',3557,127),(161,162,b'PZLX151\0',3705,2047)]:
        b = rows[asset][0]
        ck(asset, struct.unpack_from('<8sII',b)==(magic,count,0) and len(b)==16+count*8)
        starts, vals = zip(*struct.iter_unpack('<II',b[16:]))
        ck(asset, starts[0]==0 and list(starts)==sorted(set(starts)) and starts[-1]<=0x10ffff)
        ck(asset, {v&63 for v in vals}==set(range(48)) and max(vals)<=mask)
        table = []
        for i, end in enumerate((*starts[1:],0x110000)):
            table.extend([vals[i]]*(end-starts[i]))
        for c, name in zip('Aক১7 \r\n\u200d।(,', 'AL AL NU NU SP CR LF ZWJ BA OP IS'.split()):
            ck(asset, classes[table[ord(c)]&63]==name,c)
        tables[asset] = table
        f = native(k,S,P,Q,Q)
        ptr, size = data[asset]
        for cp, value in enumerate(table):
            ck(k, f(ptr,size,cp)==(-22 if 0xd800<=cp<=0xdfff else value),cp)
        ck(k, f(ptr,size,0x110000)==-22)
        ck(k, f(ptr,size-1,65)==-22)
        ck(k, f(*data[161 if asset==154 else 154],65)==-22)
    ck(161, all((b&127)==a for a,b in zip(tables[154],tables[161])))

def test_keysyms():
    for k in [146,153,176,185]:
        f = native(k,Q,Q,Q)
        def insertion(c):
            b = c.encode()
            return (int.from_bytes(b,'little')<<32) | (len(b)<<16) | 6
        special = {0xff0d:insertion('\n'),0xff8d:insertion('\n'),0xff52:12,0xff54:13}
        for state in range(256):
            forbidden = state & 0xec
            for cp in range(0x980,0xa00):
                ck(k, f(cp|0x1000000,state)==(0 if forbidden else insertion(chr(cp))), (cp,state))
            for key, action in special.items():
                sh = ((state&1)<<8) if action in (12,13) else 0
                ck(k, f(key,state)==(0 if forbidden or k==146 else action|sh), (key,state))
            for c in 'AV 19':
                expected = 0 if forbidden else insertion(c)
                if state&4 and not state&0xe8:
                    expected = {'A':5,'V':11}.get(c,0)
                ck(k, f(ord(c),state)==expected, (c,state))
            if k in (176,185):
                ck(k, f(0x1002014,state)==(0 if forbidden else insertion('—')),state)
            if k==185:
                ck(k, f(0xe9,state)==(0 if forbidden else insertion('é')),state)
                ck(k, f(0x1000301,state)==(0 if forbidden else insertion('\u0301')),state)

# On this particular tailored test corpus the differences against the
# default policy are all suppressed by the default LB25 pairs. Reverse
# direction differences beyond the corpus are tested separately below.
lb25 = set('CLPO CPPO CLPR CPPR NUPO NUPR POOP PONU PROP PRNU HYNU ISNU NUNU SYNU'.split())
def corpus():
    path = Path(sys.argv[3]) if len(sys.argv)>3 else Path(__file__).resolve().parents[1]/'r30ch/ucd/line-break-test.txt'
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='f6f620e999834d492b7a476a608ffe8c89d4ff5ccc23d3a449752a1d2f3f1f1e'
    for line in raw.decode().splitlines():
        if line.startswith('#'):
            continue
        parts = line.split()
        cps = [int(x,16) for x in parts[1::2]]
        names = [classes[tables[161][c]&63] for c in cps]
        text = ''.join(map(chr,cps)).encode()
        want = bytearray(len(text)+1)
        want[-1] = 2
        j = 0
        changes = []
        for i,c in enumerate(cps):
            if parts[i*2]=='÷':
                want[j] = 2 if names[i-1] in ('BK','CR','LF','NL') else 1
                h = i-1
                while h>=0 and names[h] in ('CM','ZWJ'):
                    h -= 1
                if h>=0 and names[h]+names[i] in lb25:
                    changes.append(j)
            j += len(chr(c).encode())
        default = want.copy()
        for j in changes:
            default[j] = 0
        yield text,set(names),bytes(want),bytes(default)

coverage = {}
def test_maps():
    profiles = {156:set(classes[:17]),159:set(classes[:17])|set('AI XX CJ B2 BA BB CB CL EX HY IN NS H2 H3 JL JV JT'.split()),
                163:set(classes)-set('SG AK AP AS VF VI'.split()),165:set(classes)-{'SG'},167:set(classes)-{'SG'}}
    cases = list(corpus())
    assert len(cases)==10274 and sum(t!=d for _,_,t,d in cases)==34
    for k, profile in profiles.items():
        asset = 154 if k<=159 else 161
        f = native(k,S,P,Q,P,Q,P,Q)
        def check(text,expected):
            src = buf(text)
            blank = b'!'*(len(text)+3)
            dst = buf(blank)
            args = (src,len(text),*data[asset])
            ret = f(*args,C.byref(dst,1),len(text)+1)
            if isinstance(expected,int):
                ck(k,ret==expected and dst.raw==blank,(text,ret,expected))
            else:
                ck(k,ret==len(expected) and dst.raw==b'!'+expected+b'!',(text,ret,expected,dst.raw))
                ck(k,f(*args,None,0)==ret)
        admitted = 0
        for text,used,tailored,default in cases:
            admitted += used<=profile
            check(text,(default if k==167 else tailored) if used<=profile else -95)
        coverage[k] = dict(admitted=admitted, refused=len(cases)-admitted)
        check(b'', b'\2')
        check(b'a'*1024, bytes(1024)+b'\2')
        check('ক ক\r\nকি'.encode(), b'\0'*4+b'\1'+b'\0'*4+b'\2'+b'\0'*5+b'\2')
        for bad in (b'\xc0\x80',b'\xe0',b'\xed\xa0\x80',b'\xf4\x90\x80\x80'):
            check(bad,-84)
        dst = buf(b'!!!!')
        ck(k,f(b'abc',3,*data[asset],dst,3)==-28 and dst.raw==b'!!!!')
        ck(k,f(b'abc',3,*data[161 if asset==154 else 154],dst,4)==-22 and dst.raw==b'!!!!')
        if k>=163:
            for pair in (b')$',b'$[',b'/1',b',1'):
                check(pair,bytes([0,0 if k==167 else 1,2]))
            check(b'1,%',bytes([0,0,1 if k==167 else 0,2]))

def test_actions():
    for k in [145,152,158,160,164,166,168,175,184]:
        f = native(k,S,P,Q,Q,Q,P,Q)
        shape = {175:169,184:177}.get(k,137)
        line = 154 if k in (158,160) else 161
        def run(initial,action,expected,text='',shift=0,width=128,short=False,bad_asset=False):
            s,c,a,clip = initial
            body = struct.pack('<4I',len(s.encode()),c,a,len(clip.encode())) + bytes(16)
            body += s.encode().ljust(1024,b'\0') + clip.encode().ljust(1024,b'\0')
            state = buf(b'!'+body+b'?')
            raw = text if isinstance(text,bytes) else text.encode()
            src = buf(raw)
            fields = [*data[shape],*data[133],C.addressof(src) if raw else 0,len(raw),width]
            if k>=158:
                fields.extend(data[line])
            if bad_asset:
                fields[1] -= 1
            desc = (Q*len(fields))(*fields)
            ret = f(C.byref(state,1),2080,action,shift,desc,C.sizeof(desc)-short)
            if isinstance(expected,int):
                ck(k,ret==expected and state.raw==b'!'+body+b'?',(action,ret,expected,text[:24]))
            else:
                b = state.raw[1:-1]
                n,c,a,m = struct.unpack_from('<4I',b)
                ck(k,ret==0 and n<=1024 and m<=1024 and b[16:32]==bytes(16)
                   and state.raw[:1]+state.raw[-1:]==b'!?',(action,ret,text[:24]))
                actual = (b[32:32+n].decode(),c,a,b[1056:1056+m].decode())
                ck(k,actual==expected,(action,actual,expected))
        blank = ('',0,0,'')
        pair = ('কিক্ষ',5,5,'')
        selection = ('কিক্ষ',2,5,'')
        run(blank,6,pair,'কিক্ষ')
        run(pair,1,selection,shift=1)
        run(selection,9,('কিক্ষ',2,5,'ক্ষ'))
        run(selection,10,('কি',2,2,'ক্ষ'))
        run(('কি',2,2,'ক্ষ'),11,('কিক্ষ',5,5,'ক্ষ'))
        run(pair,7,('কি',2,2,''))
        run(('কিক্ষ',2,2,''),8,('কি',2,2,''))
        run(pair,3,('কিক্ষ',0,0,''))
        run(('কিক্ষ',0,0,''),2,('কিক্ষ',2,2,''))
        run(selection,4,pair)
        run(pair,5,('কিক্ষ',5,0,''))
        run(selection,6,('কি ',3,3,''),' ')
        run(selection,6,-84,b'\xff')
        run(selection,6,-95,'😀')
        run(selection,6,-22,'ক',short=True)
        run(selection,6,-22,'ক',bad_asset=True)
        run(selection,6,-22,'ক',width=1025)
        run(selection,12,-22)
        run(('কি',1,1,''),1,-34)
        run((' '*1024,1024,1024,'কি'),6,-28,'ক')
        if k==145:
            run(blank,6,-28,'ক',width=1)
            run(blank,6,-95,'\n')
        else:
            run(blank,6,('ক\nকি',4,4,''),'ক\nকি',width=1)
            run(blank,6,('\n'*1024,1024,1024,''),'\n'*1024)
            run(blank,6,-28,'ক'*100,width=0)
            run(blank,6,('ক'*100,100,100,''),'ক'*100,width=45)
            run(blank,6,-22,'ক',width=961)
        if k>=158:
            run(blank,6,-95 if k==158 else ('ক।',2,2,''),'ক।')
        if k in (175,184):
            s = 'কি 1,2% — ক।'
            run(blank,6,(s,len(s),len(s),''),s,width=34)
        s = 'AV café\nবাংলা'
        run(blank,6,(s,len(s),len(s),'') if k==184 else -95,s)
        if k==184:
            run(('e\u0301',2,2,''),7,blank)

def test_layout():
    doc = native(147,S,P,Q,P,Q,P,Q)
    desc = (Q*4)(*data[137],*data[133])
    # Glyph IDs and font advances independently obtained with HarfBuzz 10.2.0
    # from r30cc/source/NotoSansBengali-Regular.ttf (SHA-256 9bb35b35…46018).
    # These preselected graphemes each have one uniform logical byte extent.
    units = {'ক':[(20,807)], ' ': [(3,260)], 'কি':[(55,266),(20,807)],
             'ক্ষ':[(129,919)], '\n':[(0xffffffff,0)]}
    wrap = {148:native(148,S,P,Q,Q,Q,P,Q),157:native(157,S,P,Q,Q,P,P,Q),
            183:native(183,S,P,Q,Q,P,P,Q)}
    hit = native(149,S,P,Q,Q,Q,S,S)
    reveal = native(150,S,P,Q,Q,Q,Q,Q)
    rng = random.Random(300147)
    def viewport(stops, ptr):
        count = len(stops)
        for i,(_,r,x,_) in enumerate(stops):
            ck(149,hit(ptr,count,0,0,x,r*64)==i,(i,stops))
            w,h = rng.randrange(1,100),rng.randrange(64,201)
            sx,sy = rng.randrange(121),rng.randrange(257)
            def scroll(old,minimum,maximum,extent):
                return max(0,min(extent, max(minimum,min(maximum,old))))
            left = scroll(sx,x-w+1,x,max(t[2] for t in stops)-w+1)
            top = scroll(sy,(r+1)*64-h,r*64,(stops[-1][1]+1)*64-h)
            ck(150,reveal(ptr,count,i,sx,sy,w|(h<<32))==left|(top<<32),i)
            px,py = rng.randrange(-128,128),rng.randrange(-180,600)
            row = min(stops[-1][1],max(0,(py+sy)//64))
            best = min((j for j,t in enumerate(stops) if t[1]==row),
                       key=lambda j:(abs(stops[j][2]-px-sx),-j))
            ck(149,hit(ptr,count,sx,sy,px,py)==best,(i,stops))
        ck(149,hit(ptr,count,961,0,0,0)<0)
        ck(150,reveal(ptr,count,count,0,0,1|(64<<32))<0)

    def expected(groups,width,word):
        stops = [(0,0,0,0)]
        row = 0
        def px(v):
            return (32*v+500)//1000
        at = 0
        while at<len(groups):
            if groups[at][0]=='\n':
                _,end,idx,_ = groups[at]
                at += 1
                row += 1
                stops.append((end,row,0,idx))
                continue
            end = at
            pen = 0
            last_space = None
            while end<len(groups) and groups[end][0]!='\n':
                name,_,_,advance = groups[end]
                if width and end>at and px(pen+advance)>width:
                    if word and last_space:
                        end = last_space
                    break
                pen += advance
                end += 1
                if name==' ' and end<len(groups) and groups[end][0] not in (' ','\n'):
                    last_space = end
            pen = 0
            for _,off,idx,advance in groups[at:end]:
                pen += advance
                if px(pen)>960:
                    return -28
                stops.append((off,row,px(pen),idx))
            at = end
            if at<len(groups) and groups[at][0]!='\n':
                row += 1
                stops.append((off,row,0,idx))
        return stops

    def layout(seq,width,latin=False):
        text = ''.join(seq).encode()
        glyphs,groups = [],[]
        off = 0
        flags = bytearray(len(text)+1)
        flags[-1] = 2
        for j,name in enumerate(seq):
            end = off+len(name.encode())
            glyph = [(954,625)] if name=='A' else units[name]
            glyphs.extend(struct.pack('<IiiiII',gid,advance,0,0,off,end) for gid,advance in glyph)
            groups.append((name,end,len(glyphs),sum(x[1] for x in glyph)))
            if name=='\n':
                flags[end] = 2
            elif name==' ' and j+1<len(seq) and seq[j+1] not in (' ','\n'):
                flags[end] = 1
            off = end
        raw_g = b''.join(glyphs)
        g = buf(b'!'+raw_g+b'?')
        gp = C.byref(g,1)
        if not latin:
            g = buf(b'!'*(max(len(raw_g),24)+2))
            gp = C.byref(g,1)
            args = (buf(text),len(text),desc,32)
            ck(147,doc(*args,None,0)==len(glyphs))
            if len(glyphs)>1:
                ck(147,doc(*args,gp,len(glyphs)-1)==-28 and g.raw==b'!'*len(g))
            ck(147,doc(*args,gp,max(1,len(glyphs)))==len(glyphs) and g.raw==b'!'+raw_g.ljust(24,b'!')+b'!',seq)
        fmap = buf(bytes(flags))
        d = buf(struct.pack('<QII',C.addressof(fmap),width,len(flags)))
        for k,f in wrap.items():
            if latin and k!=183:
                continue
            args = (gp,len(glyphs),len(text),width if k==148 else d)
            stops = expected(groups,width,k!=148)
            if stops==-28:
                ck(k,f(*args,None,0)==-28)
                continue
            out = b''.join(struct.pack('<4I',*q) for q in stops)
            s = buf(b'!'*(len(out)+2))
            sp = C.byref(s,1)
            ck(k,f(*args,None,0)==len(stops),(seq,k,width))
            if len(stops)>1:
                ck(k,f(*args,sp,len(stops)-1)==-28 and s.raw==b'!'*len(s))
            ck(k,f(*args,sp,len(stops))==len(stops) and s.raw==b'!'+out+b'!',(seq,width))
            if k==148:
                viewport(stops,sp)
    for bad in [b'\xff',b'A',b'\r\n']:
        dst = buf(b'!'*72)
        ck(147,doc(bad,len(bad),desc,32,dst,3)<0 and dst.raw==b'!'*72)
    for w in (0,1,64,80,128,960):
        for seq in ([],['\n','\n'],['ক',' ','কি','ক্ষ'],['ক']*40,['ক্ষ','\n','কি','ক','\n']):
            layout(seq,w)
        layout(list('AA AAA\nA ক'),w,True)
    for _ in range(240):
        layout(rng.choices(list(units),k=rng.randrange(3,27)),rng.randrange(1,240))
    # Pixel copy at signed placements clipped to destination and source.
    blit = native(151,S,P,Q,P,Q,P,Q)
    for _ in range(320):
        dw,dh,sw,sh = [rng.randrange(1,13) for _ in range(4)]
        x,y = rng.randrange(-sw,dw+2),rng.randrange(-sh,dh+2)
        x0,x1 = sorted(rng.sample(range(dw+1),2))
        y0,y1 = sorted(rng.sample(range(dh+1),2))
        d = buf(struct.pack('<4I2i4I',dw,dh,sw,sh,x,y,x0,y0,x1,y1))
        a,b = rng.randbytes(dw*dh*4),rng.randbytes(sw*sh*4)
        dst,src = buf(b'!'+a+b'?'),buf(b)
        ptr = C.byref(dst,1)
        ck(151,blit(ptr,dw*dh,src,sw*sh,d,39)<0 and dst.raw==b'!'+a+b'?')
        pixels = bytearray(a)
        copied = 0
        for j in range(y0,y1):
            for i in range(x0,x1):
                if 0<=j-y<sh and 0<=i-x<sw:
                    p,q = (dw*j+i)*4,(sw*(j-y)+i-x)*4
                    pixels[p:p+4] = b[q:q+4]
                    copied += 1
        ck(151,blit(ptr,dw*dh,src,sw*sh,d,40)==copied and dst.raw==b'!'+pixels+b'?' and src.raw==b)

if __name__=='__main__':
    start = time.monotonic()
    for test in (test_layout,test_actions,test_keysyms,test_properties,test_maps):
        test()
        print('PASS',test.__name__,flush=True)
    assert set(checks)==wanted and set(calls)==wanted-assets
    result = {'catalog_sha256':SHA,'record_count':len(wanted),'callable_ids':sorted(calls),
              'read_only_data_ids':sorted(assets),'checked_call_count':sum(calls.values()),
              'oracle_check_count':sum(checks.values()),'line_vector_counts':coverage,
              'rows':[{'id':k,'native_calls':calls[k],'checks':checks[k],
                       'mode':'R' if rows[k][1] else 'RX','sha256':rows[k][2]} for k in sorted(wanted)],
              'wall_s':round(time.monotonic()-start,3)}
    output = json.dumps(result,indent=2)+'\n'
    print(output,end='')
    if len(sys.argv)>2:
        Path(sys.argv[2]).write_text(output)
