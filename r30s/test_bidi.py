"""Offline semantic replay of ID 186 data and native entries 187–208.

Usage: python3 -B r30s/test_bidi.py [CATALOG [UCD_DIR [HISTORICAL_FONT]]]
Requires Debian unicode-data 15.1 or byte-identical UCD files and fontTools.
Unicode corpora and historical glyph-ID tests check reusable components.
Only English and Bengali are targeted for application text.
"""
import ctypes as C
from hashlib import sha256
from io import BytesIO
import mmap
from pathlib import Path
import struct
import sys

from fontTools.ttLib import TTFont

if not __debug__:
    raise SystemExit('Assertions required')
ROOT = Path(__file__).resolve().parents[1]
CAT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'r30r/expanded.pzc'
UCD = Path(sys.argv[2]) if len(sys.argv) > 2 else Path('/usr/share/unicode')
FONT = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT/'r30cy/source/NotoNaskhArabic-Regular.ttf'
if len(sys.argv) <= 3 and not FONT.exists():
    FONT = Path('/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf')
CLASSES = 'L R AL EN ES ET AN CS NSM BN B S WS ON LRE LRO RLE RLO PDF LRI RLI FSI PDI'.split()
N = 0x110000
MASK = 65535
GUARD = bytes(range(32))
P, Q, S = C.c_void_p, C.c_uint64, C.c_int64


def pinned(path, digest):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == digest, ('Wrong input', path)
    return data


def load():
    raw = pinned(CAT, '91206a80e095ed5470e00e6614a7751cf58aa7bb8b9d2d546f16aae1ae199898')
    pos = 24 + 170*56
    assert struct.unpack_from('<8s4I', raw) == (b'PZCAT01\0', 1, 170, len(raw)-pos, 0)
    records = {}
    for k in range(170):
        i, version, size, align, kind, zero, digest = struct.unpack_from('<6I32s', raw, 24+56*k)
        body = raw[pos:pos+size]
        pos += size
        if 186 <= i <= 208:
            assert (version, align, kind, zero) == (1, 16, int(i == 186), 0)
            assert sha256(body).digest() == digest
            records[i] = body
    assert pos == len(raw) and set(records) == set(range(186, 209))
    assert len(records[186]) == 28384
    signatures = {187:'pqq', 188:'pqpqqq', 189:'pqqpqq', 191:'pqqpqq', 193:'pqqpqq',
                  199:'pqpppq', 201:'pqq', 202:'pqpppq', 204:'q', 205:'qq',
                  207:'qq', 208:'pqpq'}
    calls, maps = {}, []
    for i in range(186, 209):
        buf = mmap.mmap(-1, len(records[i]), prot=mmap.PROT_WRITE | mmap.PROT_READ)
        buf.write(records[i])
        address = C.addressof(C.c_char.from_buffer(buf))
        assert C.CDLL(None).mprotect(P(address), Q(len(buf)), 1 if i == 186 else 5) == 0
        maps.append(buf)
        if i == 186:
            calls[i] = address
        else:
            args = [P if x == 'p' else Q for x in signatures.get(i, 'pqpqpq')]
            calls[i] = C.CFUNCTYPE(S, *args)(address)
    return calls, maps


def rows(name, digest, defaults=False):
    raw = pinned(UCD/(name+'.txt'), digest)
    for line in raw.decode('utf-8').splitlines():
        if defaults and line.startswith('# @missing:'):
            line = line.split(':', 1)[1]
        data = line.partition('#')[0].strip()
        if data:
            yield data


def expand(rows, value):
    data = bytearray(N)
    for line in rows:
        region, field = (s.strip() for s in line.split(';'))
        bounds = region.split('..')
        first, last = int(bounds[0], 16), int(bounds[-1], 16)
        data[first:last+1] = bytes([value(field)])*(last-first+1)
    return data


def properties():
    defaults = {'Left_To_Right':'L', 'Right_To_Left':'R', 'Arabic_Letter':'AL',
                'European_Terminator':'ET'}
    classes = expand(rows('extracted/DerivedBidiClass',
        'b57884c59a3a5348d86faed39965bbddb4e4493d3c16c1ec378ec26bfb5821be', True),
        lambda v: CLASSES.index(defaults.get(v, v)))
    mirrored = expand(rows('extracted/DerivedBinaryProperties',
        'f47f4a84614038c979f34a19b1ff69a39313482249fbedee62e28872de2ce029'),
        lambda v: int(v == 'Bidi_Mirrored'))
    join = expand(rows('extracted/DerivedJoiningType',
        '2e0ed3733272299007cf0b76e84a8a653192d99a4429d2232fffcabccfd2d462'), 'URLDCT'.index)
    glyph = expand(rows('extracted/DerivedGeneralCategory',
        '760720ac034f96b630a3055879a744e0907184e8aa811e89ba34583a7a487e85'),
        lambda v: 1 if v[0] == 'M' else 2 if v[0] in 'LNPS' else 0)
    pairs, mirrors = {}, {}
    for line in rows('BidiBrackets', '2f0531dc6a2aafa7462c7f89008c2845ade52e51267ac5ba39339adeefb8fe53'):
        cp, mate, side = (s.strip() for s in line.split(';'))
        pairs[int(cp, 16)] = (int(mate, 16)+1)*256 + {'o':64, 'c':128}[side]
    for line in rows('BidiMirroring', '8116a6eea6a7ff8c15b2cfda2d50cfe92fe90d05f95145daf09a510595a65aa5'):
        a, b = line.split(';')
        mirrors[int(a, 16)] = int(b, 16)
    return classes, mirrored, join, glyph, pairs, mirrors


def check_properties():
    prop, decision, joining = fn[187], fn[201], fn[204]
    for cp in range(N):
        mate = mirrors.get(cp, -1)
        mask = classes[cp] + mirrored[cp]*32 + pairs.get(cp, 0) + ((mate+1) << 29)
        even = cp + (glyph[cp] << 32)
        odd = even
        if mirrored[cp]:
            odd = (mate if mate >= 0 else cp) + ((glyph[cp] + (4 if mate >= 0 else 8)) << 32)
        want = (mask, even, odd, join[cp]) if not 0xd800 <= cp <= 0xdfff else (-22,)*4
        got = (prop(asset, 28384, cp), decision(asset, cp, 126),
               decision(asset, cp, 1), joining(cp))
        assert got == want, (hex(cp), got, want)
    for cp in [N, 2**32, 2**64-1]:
        assert prop(asset, 28384, cp) == decision(asset, cp, 0) == joining(cp) == -22
    assert prop(asset, 28383, 65) == prop(None, 28384, 65) == decision(asset, 65, 127) == -22
    print('PASS 186/187, 201, 204 Unicode 15.1 properties, both mirror parities and joining on',
          N-2048, 'valid scalars plus 2048 surrogate refusals per lookup', flush=True)


def levels(field):
    return bytes(255 if t == 'x' else int(t) for t in field.split())


def mapping(n, field):
    order = list(map(int, field.split()))
    inverse = [MASK]*n
    for v, original in enumerate(order):
        inverse[original] = v
    return struct.pack('<'+'H'*n, *(order+[MASK]*(n-len(order)))), struct.pack('<'+'H'*n, *inverse)


def official():
    # The Unicode files describe a single paragraph and one line. Only fields
    # actually present in the official test data are used as conformance checks.
    out = C.create_string_buffer(8192)
    single = fn[200]
    def check(text, mode, expected, maps):
        n = len(expected)
        assert single(text, len(text), asset, mode, out, 1024) == n, text
        raw = out[:8*n]
        assert raw[6::8] == expected, (text, mode, expected, raw[6::8])
        for offset, want in zip((0, 2), maps):
            assert raw[offset::8] == want[::2] and raw[offset+1::8] == want[1::2], (text, mode)
        assert raw[4::8] == raw[5::8] == raw[7::8] == bytes(n)
    cases = modes = 0
    for line in rows('BidiCharacterTest', '18507f7ec57ec8155b7771dbc88f3e3201ad08eba4dba70e4e095ef628020fa8'):
        chars, mode, base, lv, order = line.split(';')
        text = ''.join(chr(int(x, 16)) for x in chars.split()).encode()
        assert fn[188](text, len(text), asset, 28384, int(mode), 0) == int(base), line
        expected = levels(lv)
        check(text, int(mode), expected, mapping(len(expected), order))
        cases += 1
    # One non-bracket representative per abstract bidi class.
    reps = 'ক\u200f\u061c1+$\u0660,\u0301\u00ad\n\t !\u202a\u202d\u202b\u202e\u202c\u2066\u2067\u2068\u2069'
    assert [classes[ord(c)] for c in reps] == list(range(len(CLASSES)))
    tokens = dict(zip(CLASSES, (c.encode() for c in reps)))
    for line in rows('BidiTest', '23413900dddcd2a246440f1f0cf27a3e1e62b3d0aebfa8f44ce241f5950fe956'):
        if line.startswith('@Levels:'):
            expected = levels(line.split(':')[1])
        elif line.startswith('@Reorder:'):
            maps = mapping(len(expected), line.split(':')[1])
        elif not line.startswith('@'):
            seq, bits = line.split(';')
            text = b''.join(tokens[x] for x in seq.split())
            for mask, mode in ((1, 2), (2, 0), (4, 1)):
                if int(bits, 16) & mask:
                    check(text, mode, expected, maps)
                    modes += 1
    assert (cases, modes) == (91707, 770241)
    print('PASS 188 paragraph fields', cases, 'and 200 L1 levels + L2 forward/inverse maps',
          cases+modes, 'Unicode vectors inclusive of', modes, 'class-mode cases', flush=True)


def u32(items):
    return struct.pack('<'+'I'*len(items), *items)


def descriptor(base, ends):
    buf = C.create_string_buffer(u32(ends))
    return (Q*3)(base, C.addressof(buf), len(ends)), buf


def checked(i, arguments, count, expected, alias=False):
    # The explicit/graph/weak ABIs put the reserved word last.
    def run(out, capacity):
        call = (*arguments, out, capacity)
        return fn[i](*call, 0) if i in (189, 191, 193) else fn[i](*call)
    assert run(None, 0) == count, (i, 'query')
    size = max(len(arguments[0]), len(expected))
    poisoned = bytes([0xbd])*size
    if alias:
        poisoned = arguments[0] + poisoned[len(arguments[0]):]
    initial = GUARD+poisoned+GUARD
    buf = C.create_string_buffer(initial, len(initial))
    ptr = C.byref(buf, len(GUARD))
    if alias:
        arguments = (ptr, *arguments[1:])
    if count:
        assert run(ptr, count-1) == -28 and buf.raw == initial, (i, 'capacity')
    assert run(ptr, max(count, 1)) == count, (i, count)
    assert buf.raw == GUARD+expected+poisoned[len(expected):]+GUARD, (
        i, buf.raw[32:32+len(expected)].hex(), expected.hex())


def visual_records(word, order, line, final, display):
    n = len(word)
    inverse = [MASK]*n
    for slot, logical in enumerate(order):
        inverse[logical] = slot
    records = bytearray()
    for i, ch in enumerate(word):
        cp, level = ord(ch), final[i]
        flags, candidate = 0, cp
        if display and level != 255:
            flags = glyph[cp]
            if level % 2 and mirrored[cp]:
                flags |= 4 if cp in mirrors else 8
                candidate = mirrors.get(cp, cp)
        records += struct.pack('<HHHBB', order[i] if i < len(order) else MASK,
                               inverse[i], line[i], level, flags)
        if display:
            records += struct.pack('<II', cp, candidate)
    return bytes(records)


def stages():
    # Hand-derived records at each rule boundary. Each group is
    # (logical members in sequence order, sos, eos). Indices start at zero.
    # Isolates bridge non-adjacent runs. The override sample retains the
    # original nonspacing marks for L3 but removes RLO/PDF from visual slots.
    def sample(word, mode, base, explicit_levels, groups, weak, neutral, implicit,
               final, l2, l3, overrides=(), matches=None):
        n = len(word)
        raw = word.encode()
        assert fn[188](raw, len(raw), asset, 28384, mode, 0) == base
        scalars = u32(list(map(ord, word)))
        cls = bytes(classes[ord(ch)] for ch in word)
        desc, owner = descriptor(base, [n] if n else [])
        implicit = levels(implicit)
        final = levels(final)
        explicit_levels = levels(explicit_levels)
        assert len(explicit_levels) == len(implicit) == len(final) == len(weak) == len(neutral) == n
        graph = [struct.pack('<HH4B', MASK, MASK, 255, 255, 255, 1)]*n
        for members, sos, eos in groups:
            for pos, k in enumerate(members):
                nxt = members[pos+1] if pos+1 < len(members) else MASK
                flags = 2*int(pos == 0) + 4*int(nxt == MASK)
                graph[k] = struct.pack('<HH4B', members[0], nxt, sos, eos, explicit_levels[k], flags)
        x, w, b, resolved = [], [], [], []
        for k, original in enumerate(cls):
            removed = int(explicit_levels[k] == 255)
            x.append(bytes([original, 1 if k in overrides else original, explicit_levels[k], removed]))
            w.append(x[k]+graph[k]+bytes([weak[k], 0, 0, 0]))
            peer, n0, flags = (matches or {}).get(k, (MASK, weak[k], 0))
            b.append(w[k]+struct.pack('<IHBB', ord(word[k]), peer, n0, flags))
            resolved.append(b[k]+bytes([neutral[k], implicit[k], final[k]])+bytes(5))
        explicit = b''.join(x)
        for i, inp, output in [
                (189, (cls, n, base), explicit),
                (191, (explicit, n, base), b''.join(graph)),
                (193, (explicit, n, base), b''.join(w)),
                (195, (scalars, n, asset, base), b''.join(b)),
                (197, (scalars, n, asset, base), b''.join(resolved)),
                (199, (scalars, n, asset, desc), visual_records(word, l2, [0]*n, final, False)),
                (202, (scalars, n, asset, desc), visual_records(word, l3, [0]*n, final, True))]:
            for alias in (False, True):
                checked(i, inp, n, output, alias)
                checked(i+1, (raw, len(raw), asset, mode), n, output, alias)
    sample('', 2, 0, '', [], [], [], '', '', [], [])
    sample('A(ক্ষি)9', 2, 0, '0 0 0 0 0 0 0 0', [(range(8), 0, 0)],
           [0, 13, 0, 0, 0, 0, 13, 0], [0]*8, '0 0 0 0 0 0 0 0', '0 0 0 0 0 0 0 0',
           range(8), range(8), matches={1:(6, 0, 5), 6:(1, 0, 6)})
    sample('A\u2067কি\u2069Z', 2, 0, '0 0 1 1 0 0',
           [([0, 1, 4, 5], 0, 0), ([2, 3], 1, 1)], [0, 20, 0, 0, 22, 0], [0]*6,
           '0 0 2 2 0 0', '0 0 2 2 0 0', range(6), range(6))
    sample('1+2', 1, 1, '1 1 1', [(range(3), 1, 1)], [3]*3, [3]*3,
           '2 2 2', '2 2 2', range(3), range(3))
    sample('A\t১২ ', 1, 1, '1 1 1 1 1', [(range(5), 1, 1)], [0, 11, 0, 0, 12],
           [0, 0, 0, 0, 1], '2 2 2 2 1', '2 1 2 2 1', [4, 2, 3, 1, 0], [4, 2, 3, 1, 0])
    sample('A\u202e(কি)e\u0301\u202cZ', 0, 0, '0 x 1 1 1 1 1 1 x 0',
           [([0], 0, 1), (range(2, 8), 1, 1), ([9], 1, 0)],
           [0, 255]+[1]*6+[255, 0], [0, 255]+[1]*6+[255, 0],
           '0 x 1 1 1 1 1 1 x 0', '0 x 1 1 1 1 1 1 x 0',
           [0, 7, 6, 5, 4, 3, 2, 9], [0, 6, 7, 5, 3, 4, 2, 9], overrides=range(2, 8))
    print('PASS 188–203 six hand-derived paragraphs, 14 array ABIs, alias and separate buffers, '
          'queries, capacity refusals, X9, X10, W, N, I, L1–L4', flush=True)


def split_lines():
    # All 512 partitions of the RLO example. The sole odd run reverses
    # independently within each line. A base and its mark can be restored
    # only if both fall on the same line.
    word = 'A\u202e(কি)e\u0301\u202cZ'
    scalars = u32(list(map(ord, word)))
    n = len(word)
    final = levels('0 x 1 1 1 1 1 1 x 0')
    for bits in range(1 << (n-1)):
        ends = [i+1 for i in range(n-1) if bits & (1 << i)] + [n]
        desc, owner = descriptor(0, ends)
        line = [sum(b <= i for b in ends) for i in range(n)]
        l2 = [0]
        for ordinal in range(len(ends)):
            l2.extend(k for k in reversed(range(2, 8)) if line[k] == ordinal)
        l2.append(9)
        l3 = l2.copy()
        for base in (3, 6):
            if line[base] == line[base+1]:
                i = l3.index(base)
                l3[i-1:i+1] = [base, base+1]
        for key, order in ((199, l2), (202, l3)):
            records = visual_records(word, order, line, final, key == 202)
            checked(key, (scalars, n, asset, desc), n, records, bool(bits & 1))
    print('PASS 199 and 202 all 512 line partitions of the mixed override paragraph', flush=True)


def historical_font():
    # Exercise pre-existing records by glyph IDs and verify their missing-glyph
    # behavior for our target scripts. This font is not used to render Bengali.
    font = TTFont(BytesIO(pinned(FONT,
        '8c67eaa2f0086872628fc3f7f760386f83c8be5c5e9a1ba3a38891237b2ac7cb')))
    cmap = font.getBestCmap()
    assert len(font.getGlyphOrder()) == 1602 and len(cmap) == 1122
    def default(cp):
        if cp not in cmap:
            return -2
        name = cmap[cp]
        return font.getGlyphID(name) + (font['hmtx'][name][0] << 16)
    for cp in list(range(32, 127)) + list(range(0x980, 0xa00)):
        for form in range(4):
            assert fn[205](cp, form) == default(cp), (cp, form)
    assert not any(cp in cmap for cp in range(0x980, 0xa00))
    assert not any(ord(ch) in cmap for ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')
    assert fn[205](32, 4) == fn[205](N, 0) == -22
    gpos = font['GPOS'].table.LookupList.Lookup[0].SubTable[0]
    base_ids = list(map(font.getGlyphID, gpos.BaseCoverage.glyphs))
    mark_ids = list(map(font.getGlyphID, gpos.MarkCoverage.glyphs))
    present = {}
    for mark_id, entry in zip(mark_ids, gpos.MarkArray.MarkRecord):
        mark = entry.MarkAnchor
        for base_id, record in zip(base_ids, gpos.BaseArray.BaseRecord):
            point = record.BaseAnchor[entry.Class]
            if point is not None:
                present[base_id, mark_id] = ((point.XCoordinate-mark.XCoordinate) & MASK) + (
                    ((point.YCoordinate-mark.YCoordinate) & MASK) << 16)
    anchor = fn[207]
    for i in range(1602):
        for j in range(1602):
            assert anchor(i, j) == present.get((i, j), -2), (i, j)
    assert present and anchor(1602, 0) == anchor(0, 1602) == -22

    def records(word, ends):
        data = bytearray()
        for k, ch in enumerate(word):
            cp = ord(ch)
            run = sum(v <= k for v in ends)
            value = default(cp)
            hidden = cp in (0x200c, 0x200d)
            flag = 2 if hidden else int(value == -2)
            gid, advance = (MASK, 0) if flag else (value & MASK, value >> 16)
            # These words contain no connectable pair.
            data += struct.pack('<IHHHBBBBH', cp, gid, advance, run, join[cp], 0, 0, flag, 0)
        return data

    for word in ('', 'AকিB', 'ক্\u200dষি 123', 'ক্\u200cষি ৪২', 'a'*1024, 'ক'*341+'a'):
        n = len(word)
        raw = word.encode()
        ends = [n] if n else []
        single = records(word, ends)
        for alias in (False, True):
            checked(208, (raw, len(raw)), n, single, alias)
            for lines in (ends, list(range(1, n+1))):
                args = (u32(list(map(ord, word))), n, u32(lines), len(lines))
                checked(206, args, n, records(word, lines), alias)
    print('PASS 205–208 historical font. 892 ASCII/Bengali-block form queries,',
          1602**2, 'glyph-ID pairs including', len(present), 'anchors, six shaping inputs.',
          'No Bengali-block or English-letter glyphs in this font.', flush=True)


def refusals():
    # Invalid arguments must leave the complete output and guards untouched.
    poison = GUARD + bytes([0xa9])*32768 + GUARD
    dst = C.create_string_buffer(poison, len(poison))
    ptr = C.byref(dst, 32)
    hits = {k:0 for k in range(188, 209) if k not in (201, 204, 205, 207)}
    def bad(i, *args, status=-22):
        ret = fn[i](*args)
        assert (ret == status if status is not None else ret < 0) and dst.raw == poison, (i, ret)
        hits[i] += 1
    for text in (b'x\xff', b'\xe0\x80\x80', b'\xf0\x9f', b'\xc0\x80', b'\xed\xb0\x80', b'\xf4\x90\x80\x80'):
        bad(188, text, len(text), asset, 28384, 2, 0, status=None)
        bad(208, text, len(text), ptr, 1024, status=None)
        for i in (190, 192, 194, 196, 198, 200, 203):
            bad(i, text, len(text), asset, 2, ptr, 1024, status=None)
    for text, mode in ((b'a\nb', 0), (b'A'*1025, 1), (b'abc', 3)):
        bad(188, text, len(text), asset, 28384, mode, 0)
        for i in (190, 192, 194, 196, 198, 200, 203):
            bad(i, text, len(text), asset, mode, ptr, 1024)
    bad(188, b'A', 1, asset, 28384, 2, 1)
    bad(189, b'\x17', 1, 0, ptr, 1, 0)
    bad(189, b'\x00', 1, 0, ptr, 1, 1)
    for i in (191, 193):
        bad(i, bytes([0, 1, 0, 0]), 1, 0, ptr, 1, 0)
        bad(i, bytes([0, 0, 0, 1]), 1, 0, ptr, 1, 0)
    for cp in (N, 0xd800, 0xdfff):
        for i in (195, 197):
            bad(i, u32([cp]), 1, asset, 0, ptr, 1)
        bad(206, u32([cp]), 1, u32([1]), 1, ptr, 1)
    for ends in ([0, 3], [2, 2, 3], [2, 1], [1], [4], []):
        desc, owner = descriptor(0, ends)
        for i in (199, 202):
            bad(i, u32([65, 66, 67]), 3, asset, desc, ptr, 3)
        bad(206, u32([65, 66, 67]), 3, u32(ends), len(ends), ptr, 3)
    assert all(hits.values())
    print('PASS', sum(hits.values()), 'additional malformed argument or UTF-8 refusals', hits)


if __name__ == '__main__':
    fn, maps = load()
    asset = fn[186]
    try:
        classes, mirrored, join, glyph, pairs, mirrors = properties()
        check_properties()
        official()
        stages()
        split_lines()
        historical_font()
        refusals()
    finally:
        for region in maps:
            region.close()
    print('PASS 186–208. One read-only property asset and 22 native routines tested directly.')
