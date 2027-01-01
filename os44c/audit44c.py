"""Host-only release, guard-page, image and text checks against recorded VM frames."""
import ctypes as c
import struct
import hashlib
from PIL import Image
from core44c import HERE, profile, records
from app44c import program, parser, book, NAMES
from sign44c import release, NAME
import surface44 as paint
import components43u
from components43h import text
from check44 import Page
from oracle36 import project, layout, oracle, DATA


def binaries():
    pkg = release()[1][NAME]
    body, code = program(), parser()
    assert pkg[256:256+len(body)] == body
    assert body.count(code) == 1
    print('PASS release payload',len(body),'parser',len(code),'at',body.index(code))
    with profile():
        image, labels, _ = components43u.build(131072)
    offset = labels['sdk_pic']+len(records.CODE)
    for name, at, expected in [('browser surface',offset,paint.surface()),
                               ('glyph entry',offset+32768,paint.glyphs())]:
        assert text(image,at,len(expected)) == expected
        print('PASS linked',name,len(expected),hashlib.sha256(expected).hexdigest())
    return code


def documents(code):
    rx, dst, src, ro = (Page() for _ in range(4))
    assert 0 < len(code) <= 4096 and len(book()) == 4096
    c.memmove(rx.addr,code,len(code))
    c.memmove(ro.addr,book(),4096)
    rx.protect(5)
    ro.protect(1)
    fn = c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_void_p,c.c_uint,c.c_void_p)(rx.addr)

    def run(data):
        assert len(data) <= 4096
        p = src.addr+4096-len(data)
        src.protect(3)
        c.memmove(p,data,len(data))
        src.protect(1)
        c.memset(dst.addr,0xa5,4096)
        n = fn(dst.addr,p,len(data),ro.addr)
        if n < 0:
            return n
        assert 1 <= n <= 48
        rows = []
        for i in range(n):
            row = c.string_at(dst.addr+80*i,80)
            size, style, target, ordinal = row[:4]
            assert size <= 76 and style <= 7 and not any(row[4+size:])
            line = row[4:4+size].decode()
            assert (target and ordinal) if style == 2 else not (target or ordinal)
            assert 1 <= len(line) <= 44 if style < 4 else not line
            rows.append((line,style))
        assert not any(c.string_at(dst.addr+80*n,4096-80*n))
        return rows

    docs = []
    count = 0
    for name, n in zip(NAMES,[17,11,15]):
        content = (HERE/'pages'/name).read_bytes()
        for i in range(len(content)+1):
            rows = run(content[:i])
            count += 1
        assert len(rows) == n
        assert [style for _, style in rows if style >= 4] == ([4,5,6,7] if n != 15 else [])
        docs.append(rows)
    for bad in (b'<img src="other.pzi">',b'<img src="https://example.org">',
                b'<img src="river.pzi"',b'<script>x</script>',b'\xe0\xa0'):
        assert run(bad) < 0
    print('PASS guarded signed parser',count,'prefixes, 5 rejections, row counts',*[len(d) for d in docs])
    return docs


def frames():
    shots = {}
    for group, names in [('book','start browser bengali address menu'),('disk','file end'),
                         ('mouse','compact selection')]:
        log = (HERE/(group+'.log')).read_text().splitlines()
        for name in names.split():
            im = Image.open(HERE/(name+'.png')).convert('RGB')
            assert im.size == (1280,960)
            digest = hashlib.sha256(im.tobytes()).hexdigest()
            assert [line.split()[4] for line in log if line.startswith('SCREEN '+name+' ')] == [digest]
            shots[name] = im
    box = (220,328,1060,568)
    art = shots['browser'].crop(box)
    assert len(art.getcolors()) > 20
    assert all(art.tobytes() == shots[k].crop(box).tobytes() for k in ('start','bengali'))
    print('PASS',len(shots),'full RGB frames against VM logs, identical illustration across three views')
    return shots


def reference(im,rows):
    # Independent R36 layout + scalar coverage, then two rounded byte averages.
    checked = 0
    for i,(line,style) in enumerate(rows[:11]):
        if style >= 4:
            continue
        source = line.encode()
        view = project(line,len(source),len(source))
        table = layout(view,934,source)
        cl,cx = struct.unpack_from('<II',table,12)
        ink = (0x233447,0x152f42,0x0468b9,0x006f70)[style]
        desc = (960,54,12,40,ink,0xffffff,0x336591,0x66dfc5,0xffffff,256,48,0)
        raw = oracle(DATA[299],view,table,desc,cl,cl,cx)[0]
        def sample(p):
            a = (raw[p]+raw[p+3840]+1)//2
            b = (raw[p+4]+raw[p+3844]+1)//2
            return (a+b+1)//2
        scale = 3 if style == 1 else 4
        y0 = 104+30*i-(3 if style==1 else 0)
        for y in range(27):
            for x in range(400):
                p = 4*((scale*y//2)*960+scale*x//2)
                expected = tuple(sample(p+c) for c in (2,1,0))
                actual = im.getpixel((2*(110+x),2*(y0+y)))
                assert actual == expected, (line,x,y,actual,expected)
                checked += 1
    return checked


if __name__ == '__main__':
    docs = documents(binaries())
    shots = frames()
    total = sum(reference(shots[k],rows) for k,rows in zip(('browser','bengali'),docs))
    print('PASS independent text comparison',total,'logical pixels across two language views')
