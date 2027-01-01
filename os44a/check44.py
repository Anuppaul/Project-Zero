"""External native execution tests. The parser bytes are taken from the signed RX."""
import ctypes as c
import hashlib
import mmap
import random
from cryptography.exceptions import InvalidSignature
from browser44 import HERE, book, directory, parser, program, COLUMNS, ADVANCES, BUDGET
from package44 import release, verify, PUBLIC, NAME
import json


class Page:
    def __init__(self):
        self.mem = mmap.mmap(-1, 3*4096, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS, prot=3)
        self.addr = c.addressof(c.c_char.from_buffer(self.mem))+4096
        self.protect(0, -4096)
        self.protect(0, 4096)

    def protect(self, flags, offset=0):
        assert c.CDLL(None).mprotect(c.c_void_p(self.addr+offset), 4096, flags) == 0


def check():
    _, ps = release()
    pkg = ps[NAME]
    code = parser()
    offset = 256+len(program())-len(code)
    assert pkg[offset:offset+len(code)] == code and len(code) <= 4096
    rx, dest, src, ro = (Page() for _ in range(4))
    c.memmove(rx.addr, code, len(code))
    rx.protect(5)
    obj = json.loads(PUBLIC.read_text())
    for name in obj['signatures']:
        bad = json.loads(PUBLIC.read_text())
        sig = bytearray.fromhex(bad['signatures'][name])
        sig[-1] ^= 1
        bad['signatures'][name] = sig.hex()
        try:
            verify(bad)
        except InvalidSignature:
            continue
        raise AssertionError(name)
    print('PASS signed RX', len(program()), 'parser', len(code), hashlib.sha256(code).hexdigest(),
          '3 altered signatures rejected')
    fn = c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_void_p, c.c_uint, c.c_void_p)(rx.addr)
    c.memmove(ro.addr, book(), 4096)
    ro.protect(1)
    runs = 0

    def run(data):
        nonlocal runs
        runs += 1
        if isinstance(data, str):
            data = data.encode()
        assert len(data) <= 4096
        start = src.addr+4096-len(data)
        src.protect(3)
        c.memmove(start, data, len(data))
        src.protect(1)
        c.memset(dest.addr, 0xA5, 4096)
        n = fn(dest.addr, start, len(data), ro.addr)
        if n < 0:
            return n
        assert 1 <= n <= 48
        rows = []
        for i in range(n):
            row = c.string_at(dest.addr+80*i, 80)
            length, style, target, ordinal = row[:4]
            txt = row[4:4+length].decode('utf8')
            assert 1 <= len(txt) <= COLUMNS and style <= 3
            assert not any(row[length+4:])
            assert (target and ordinal) if style == 2 else not (target or ordinal)
            rows.append((txt, style, target, ordinal))
        assert not any(c.string_at(dest.addr+80*n, 4096-80*n))
        return rows

    assert run(' <H1>One</H1><h2>Two</h2>') == [('One',1,0,0), ('Two',3,0,0)]
    assert run('ab<b>c</b>d \t  e\nf') == [('abcd e f',0,0,0)]
    assert run('&amp;&lt;&gt;&quot;&apos;&nbsp;X') == [('&<>"\' X',0,0,0)]
    assert run('<A HREF="guide.html">read</A>') == [('read',2,3,1)]
    assert run('<a href="bangla.html">বাংলা ও English</a>') == [('বাংলা ও English',2,2,1)]
    for target in ['Guide.html','guide.htm','guide.htmlx','./guide.html','https://example.org','x'*500]:
        assert run('<a href="'+target+'">go</a>') == [('go',2,255,1)]
    assert run('<a href="index.html">'+'x'*42+'</a>') == [('x'*20,2,1,1)]*2+[('xx',2,1,1)]
    for invalid in ['', '\n', '<', '<h1>', '<h1>x</h2>', '<a href="">x</a>', '<a href="x"> </a>',
                    '<a href="x">xx', 'abc&', '<script>xyz</script>', '<img>', '<a href="u">a<a href="u">b</a></a>']:
        assert run(invalid) == -22, invalid
    for invalid in [b'\0',b'\xe0',b'\xe0\xa6',b'\xe0\xa7\xc0',b'\xc0\x80',b'\x7f','😎']:
        assert run(invalid) == -84
    assert run('ব'*11) == -28
    assert run('W'*20) == [('W'*11,0,0,0),('W'*9,0,0,0)]
    assert run('a<br>'*48) == [('a',0,0,0)]*48
    assert run('a<br>'*49) == run('a'*4096) == -28
    assert run('ক'*10+' '+'ব'*10) == [('ক'*10,0,0,0),('ব'*10,0,0,0)]
    assert len(directory({'index.html': bytes(3776)})) == 4096
    for files in [{},{'x.html':b''},{'../n.html':b'x'},{'x.html':bytes(3777)},
                  {str(i)+'.html':b'x' for i in range(9)}]:
        try:
            directory(files)
        except ValueError:
            continue
        raise AssertionError('unexpected book accepted')
    print('PASS markup, entities, links, bounded page, 48 rows, UTF-8 and capacity cases',runs)
    rng = random.Random(4401)
    for _ in range(1000):
        words = [rng.choice(['বাংলা','OS','a','দুই','text','word','x'*20,'দুটি','Mixed'])
                 for _ in range(rng.randint(1,50))]
        expected = []
        line = ''
        for word in words:
            joined = (line+' '+word).lstrip()
            width = sum(ADVANCES[ord(c)-32] if ord(c)<127 else 32 for c in joined)
            if len(joined)>COLUMNS or width>BUDGET:
                expected.append(line)
                line = word
            else:
                line = joined
        expected.append(line)
        assert run((' \n\t '.join(words))) == [(line,0,0,0) for line in expected]
    print('PASS 1000 deterministic bilingual word-wrap comparisons')
    for file in sorted((HERE/'pages').glob('*.html')):
        raw = file.read_bytes()
        for i in range(len(raw)):
            result = run(raw[:i])
            assert isinstance(result,list) or result in (-22,-28,-84)
        print('PASS all byte cuts',file.name,len(raw),'rows',len(run(raw)))
    print('PASS',runs,'calls with RX code, read-only input and inaccessible guard pages')

    # Exclude document reading, signature checks, setup and output decoding.
    # The per-call timings still include the ctypes transition and result check.
    import statistics
    import time
    for file, count in [('index.html',6),('bangla.html',6),('guide.html',12)]:
        data = (HERE/'pages'/file).read_bytes()
        args = (dest.addr, c.cast(c.c_char_p(data), c.c_void_p), len(data), ro.addr)
        samples = []
        for _ in range(11):
            start = time.perf_counter_ns()
            for i in range(5000):
                assert fn(*args) == count
            samples.append((time.perf_counter_ns()-start)/5000)
        print('HOST',file,'11 batches x 5000 calls, median ns/call with ctypes',
              round(statistics.median(samples)))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    check()
