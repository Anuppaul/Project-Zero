"""External verification of the R30-R visual movement transaction.

Use /usr/bin/python3 -B r30r/test_move.py CATALOG IME_VISUAL. Only pinned
catalog bytes are executed. Real Pango supplies the declared layout policy.
ICU UText and Python independently model allowed selection and byte offsets.
"""
import ctypes as C
import hashlib
import mmap
from pathlib import Path
import random
import struct
import sys
from collections import Counter

if not __debug__:
    raise SystemExit('Assertions required')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'r30p'))
from gtk_oracle import Graphemes

CAT = '91206a80e095ed5470e00e6614a7751cf58aa7bb8b9d2d546f16aae1ae199898'
P, I, U = C.c_void_p, C.c_int32, C.c_uint32
IP = C.POINTER(I)
PROVIDER = C.CFUNCTYPE(None, P, I, I, I, I, IP, IP)
MOVE = C.CFUNCTYPE(C.c_int64, P, P, P, P, I, U)
EDGE = (-1, 2**31-1)
GUARD = bytes(range(32))
STATE = struct.Struct('<5I1024s1024s')
rng = random.Random(30289)
counts = Counter()


def extract(catalog, exe):
    raw = catalog.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == CAT
    assert struct.unpack_from('<8s4I', raw) == (b'PZCAT01\0', 1, 170, len(raw)-24-170*56, 0)
    image = exe.read_bytes()
    assert image[:7] == b'\x7fELF\x02\x01\x01'
    phoff, = struct.unpack_from('<Q', image, 32)
    size, count = struct.unpack_from('<HH', image, 54)
    headers = [struct.unpack_from('<II6Q', image, phoff+i*size) for i in range(count)]
    rx, = [h for h in headers if h[:2] == (1, 5)]
    off = 24+170*56
    bodies = {}
    for i in range(170):
        num, ver, length, align, mode, zero, digest = struct.unpack_from('<6I32s', raw, 24+56*i)
        body = raw[off:off+length]
        off += length
        if num not in (288, 289):
            continue
        assert (ver, align, mode, zero) == (1, 16, 0, 0)
        assert hashlib.sha256(body).digest() == digest and image.count(body) == 1
        start = image.index(body)
        assert rx[2] <= start and start + length <= rx[2] + rx[5] and start % align == 0
        bodies[num] = image[start:start+length]
    assert off == len(raw) and set(bodies) == {288, 289}
    return bodies


def executable(body):
    buf = mmap.mmap(-1, len(body), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    buf.write(body)
    addr = C.addressof(C.c_char.from_buffer(buf))
    assert C.CDLL(None).mprotect(P(addr), C.c_size_t(len(body)), mmap.PROT_READ | mmap.PROT_EXEC) == 0
    return buf, addr


def state(raw, point=0, anchor=0):
    # Nonzero storage outside the active spans catches inadvertent full-state copies.
    return STATE.pack(len(raw), point, anchor, 0, 0, raw.ljust(1024, b'\xad'), b'\x5b'*1024)


def check(before, expected, result, layout, provider, direction, extend, *, null=None):
    buf = C.create_string_buffer(GUARD+before+GUARD, STATE.size+2*len(GUARD))
    args = [C.byref(buf, len(GUARD)), layout, adapter, provider, direction, extend]
    if null is not None:
        args[null] = None
    got = move(*args)
    assert got == result and buf.raw == GUARD+expected+GUARD, (
        before[:20].hex(), direction, extend, got, result,
        buf.raw[len(GUARD):len(GUARD)+20].hex(), expected[:20].hex())
    counts[{0:'edges', 1:'moves', -22:'refusals'}[result]] += 1


def expected(before, point, extend):
    return before[:4] + struct.pack('<II', point, struct.unpack_from('<I', before, 8)[0]
                                    if extend else point) + before[12:]


def scripted(before, sequence, result, dest=None, direction=1, extend=0, null=None):
    seen = []
    layout = 0x123456789
    @PROVIDER
    def callback(obj, strong, i, trailing, delta, out, count):
        n = len(seen)
        seen.append((obj, strong, i, trailing, delta))
        if n < len(sequence):
            index, advance = sequence[n]
            if index is not None:
                out[0] = index
            if advance is not None:
                count[0] = advance

    after = before if dest is None else expected(before, dest, extend)
    check(before, after, result, layout, callback, direction, extend, null=null)
    first = struct.unpack_from('<I', before, 4)[0]
    old = [(first, 0)] + sequence[:-1]
    assert len(seen) == len(sequence) and seen == [
        (layout, 1, i, t, direction) for i, t in old[:len(sequence)]], (seen[:8], sequence[:8])
    counts['scripted'] += 1


def invalid_and_limits():
    valid = state('aকিb'.encode(), 1, 8)
    for k in range(4):
        scripted(valid, [], -22, null=k)
    for d in (0, 2, -2, 2**31-1, -2**31):
        scripted(valid, [], -22, direction=d)
    for ext in (2, 2**32-1):
        scripted(valid, [], -22, extend=ext)
    for k in range(5):
        bad = bytearray(valid)
        struct.pack_into('<I', bad, k*4, 1025)
        scripted(bytes(bad), [], -22)
    for bad in [state(b'\xc0\x80'), state(b'a\x00b'), state(b'\xed\xa0\x80'),
                state(b'\xe0\xa0'), state(b'\xf4\x90\x80\x80'),
                state('কি'.encode(), 3, 0), state('কি'.encode(), 0, 3),
                STATE.pack(1, 1, 0, 1, 1, b'a', b'b')]:
        scripted(bad, [], -22)
    for pair in [(None, None), (0, None), (None, 0), (-2, 0), (9, 0),
                 (8, 1), (1, -1), (1, 9), (1, 2**31-1), (7, 2), (2, 0), (6, 1)]:
        scripted(valid, [pair], -22)
    for sentinel in EDGE:
        scripted(valid, [(sentinel, None)], 0)
        scripted(valid, [(1, 1), (sentinel, 0)], 0, extend=1)
    # Initial, repeated and grapheme-interior positions must not be published.
    scripted(valid, [(1, 0), (1, 1), (4, 1)], 1, 7, extend=1)
    scripted(valid, [(4, 0), (0, 0)], 1, 0, direction=-1)
    scripted(valid, [(1, 1), (2, 1)], -22)
    scripted(valid, [(1, 0)]*1025, -22)
    scripted(valid, [(4, 0)]*1025, -22)
    scripted(valid, [(1, 0)]*1024+[(1, 2)], 1, 7)
    scripted(state(b'a'*1024), [(0, 1024)], 1, 1024)
    scripted(state(b'a'*1024), [(1, 1024)], -22)
    scripted(state(('a'+'ক'*341).encode()), [(0, 342)], 1, 1024, extend=1)
    scripted(state(('ক'*341+'a').encode()), [(1023, 1)], 1, 1024)
    scripted(state(b'A\r\nB', 3, 4), [(2, 0), (1, 0)], 1, 1, -1, 1)
    scripted(state('Aক্ষিB'.encode()), [(1, 1), (1, 2), (1, 3), (1, 4)], 1, 13)
    scripted(state(('a'+'\u0301'*511+'b').encode()), [(0, 511), (0, 512)], 1, 1023)


def scalar_differential():
    for _ in range(4000):
        word = ''.join(rng.choices(['A', 'b', 'e\u0301', 'ক', 'কি', 'ক্ষি', '৪', '\r\n',
                                    'ক্\u200dষি', 'ক্\u200cষি', '\u202e', '\u202c', ' '],
                                   k=rng.randint(1, 30)))
        raw = word.encode()
        stops = icu.stops(raw)
        start, anchor = rng.choices(stops, k=2)
        before = state(raw, start, anchor)
        lo = rng.randrange(len(word)+1)
        hi = rng.randrange(lo, len(word)+1)
        point = len(word[:hi].encode())
        pair = (len(word[:lo].encode()), hi-lo)
        d, ext = rng.choice([-1, 1]), rng.randrange(2)
        if point == start or point not in stops:
            dest = rng.choice([s for s in stops if s != start])
            scripted(before, [pair, (dest, 0)], 1, dest, d, ext)
            counts['scripted_retries'] += 1
        else:
            scripted(before, [pair], 1, point, d, ext)


def pango_differential():
    so = C.CDLL('libpangocairo-1.0.so.0')
    def api(name, ret, *args):
        f = getattr(so, name)
        f.restype, f.argtypes = ret, args
        return f
    fontmap = api('pango_cairo_font_map_get_default', P)()
    ctx = api('pango_font_map_create_context', P, P)(fontmap)
    layout = api('pango_layout_new', P, P)(ctx)
    assert fontmap and ctx and layout
    set_text = api('pango_layout_set_text', None, P, C.c_char_p, I)
    set_width = api('pango_layout_set_width', None, P, I)
    set_wrap = api('pango_layout_set_wrap', None, P, I)
    step = api('pango_layout_move_cursor_visually', None, P, I, I, I, I, IP, IP)
    unref = api('g_object_unref', None, P)
    version = api('pango_version_string', C.c_char_p)().decode()
    set_wrap(layout, 2)
    try:
        for word in ('', 'A', 'AকিB', 'Aক্ষিB', 'Ae\u0301B', 'ক্\u09bcষি', 'Aক্\u200dষিB',
                     'a\u202ebcd\u202cz', '\u202eAকিB\u202c', 'Z\u2067AকিB\u2069XYZ',
                     'a\u200fকিbc\u200fz', 'বাংলা\r\nHello\n৪২', 'a\nb', 'a\tকি b',
                     'ABC বাংলা 123 ক্ষি ৪৫৬ '*3, 'ক'*341+'a', 'a'*1024):
            raw = word.encode()
            stops = icu.stops(raw)
            set_text(layout, raw, len(raw))
            for width in (-1, 56*1024):
                set_width(layout, width)
                for point in stops if len(stops) < 100 else stops[:10]+stops[-10:]+rng.sample(stops, 40):
                    for direction in (-1, 1):
                        i, trailing = point, 0
                        for _ in range(1025):
                            index, advance = I(-2), I(-1)
                            step(layout, 1, i, trailing, direction, C.byref(index), C.byref(advance))
                            i, trailing = index.value, advance.value
                            if i in EDGE:
                                result, dest = 0, None
                                break
                            assert 0 <= i <= len(raw) and 0 <= trailing <= len(raw[i:].decode())
                            dest = i + len(raw[i:].decode()[:trailing].encode())
                            if dest != point and dest in stops:
                                result = 1
                                break
                            counts['pango_retries'] += 1
                        else:
                            raise AssertionError(('Unbounded Pango move', word, width, point, direction))
                        for extend in (0, 1):
                            before = state(raw, point, rng.choice(stops))
                            after = expected(before, dest, extend) if result else before
                            check(before, after, result, layout, step, direction, extend)
                            counts['pango'] += 1
    finally:
        unref(layout)
        unref(ctx)
    return version


if __name__ == '__main__':
    bodies = extract(Path(sys.argv[1]), Path(sys.argv[2]))
    edit, movement = bodies[288], bodies[289]
    amem, adapter = executable(edit)
    vmem, address = executable(movement)
    move = MOVE(address)
    icu = Graphemes()
    try:
        invalid_and_limits()
        scalar_differential()
        version = pango_differential()
        assert counts['scripted'] + counts['pango'] == sum(counts[key] for key in ('moves','edges','refusals'))
        print('PASS ID 289 and 288 identical to executable RX bytes, ICU', icu.version,
              'Pango', version, 'guarded transactions', dict(counts))
    finally:
        icu.close()
        amem.close()
        vmem.close()
