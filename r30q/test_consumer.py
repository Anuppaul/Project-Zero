#!/usr/bin/env python3
"""External semantic/render checks and paired benchmark for ime-scalar.
Usage: test_consumer.py KIT_ROOT PATH_TO_IME_SCALAR [TIMINGS_JSON]
ICU supplies extended-grapheme boundaries; Python drives native consumers only.
"""
import ctypes as C
import ctypes.util
import hashlib
import json
from pathlib import Path
import random
import statistics
import struct
import subprocess as sp
import sys
if not __debug__:
    raise SystemExit('Assertions required')
import time

KIT = Path(sys.argv[1]).resolve()
NEW = Path(sys.argv[2]).resolve()
OLD = KIT / 'examples' / 'ime-edit'
CARD = KIT / 'examples' / 'ime-card'
assert hashlib.sha256(OLD.read_bytes()).hexdigest() == '26ec0c40c4501110441c011b853db90ae353a5ea30004df1a79a733cf4d8ed5b'
assert hashlib.sha256(CARD.read_bytes()).hexdigest() == 'b6ca638c36b7f2386118a4f55ae7b1da15308309024fcc980a60a54f177d6aa3'
# ICU UText supplies offsets in UTF-8 bytes, rather than UTF-16 code units.
soname = ctypes.util.find_library('icuuc')
assert soname
icu = C.CDLL(soname)
version = soname.split('.')[-1]
P, I, Q = C.c_void_p, C.c_int32, C.c_int64

def bind(name, restype, *argtypes):
    fn = getattr(icu, f'{name}_{version}')
    fn.restype, fn.argtypes = restype, argtypes
    return fn

open_text = bind('utext_openUTF8', P, P, P, Q, P)
close_text = bind('utext_close', P, P)
open_iter = bind('ubrk_open', P, I, C.c_char_p, P, I, P)
close_iter = bind('ubrk_close', None, P)
assign = bind('ubrk_setUText', None, P, P, P)
first = bind('ubrk_first', I, P)
advance = bind('ubrk_next', I, P)
status = I()
iterator = open_iter(0, b'root', None, 0, C.byref(status))
assert iterator and status.value <= 0

def boundaries(raw):
    status = I()
    text = open_text(None, raw, len(raw), C.byref(status))
    assert text and status.value <= 0
    try:
        assign(iterator, text, C.byref(status))
        assert status.value <= 0
        result = []
        pos = first(iterator)
        while pos != -1:
            result.append(pos)
            pos = advance(iterator)
        assert result[0] == 0 and result[-1] == len(raw)
        return result
    finally:
        close_text(text)

def scalar_offsets(raw):
    offsets = [0]
    for ch in raw.decode('utf-8', errors='strict'):
        offsets.append(offsets[-1] + len(ch.encode('utf-8')))
    return offsets

def pkt(op, raw=b'', a=0, b=0):
    return struct.pack('<4I', op, len(raw), a, b) + raw

def convert(op, raw=b'', a=0, b=0):
    if op == 0:
        a = scalar_offsets(raw)[a]
    return pkt(op, raw, a, b)

def encode(state):
    s, cursor, anchor, pre, pending = state
    return struct.pack('<5I1024s1024s', len(s),cursor,anchor,len(pre),pending,s,pre)

EMPTY = (b'', 0, 0, b'', 0)

def model(state, op, raw=b'', a=0, b=0):
    committed, cursor, anchor, pre, pending = state
    if op == 0:
        offset = scalar_offsets(raw)[a]
        assert offset in boundaries(raw)
        return committed, cursor, anchor, raw, offset
    if op == 2:
        return committed, cursor, anchor, b'', 0
    if op == 3:
        assert a in boundaries(committed) and b in boundaries(committed)
        return committed, a, b, b'', 0
    lo, hi = sorted((cursor, anchor))
    if lo == hi and op in (4,5):
        choices = boundaries(committed)
        idx = choices.index(lo)
        if op == 4 and idx:
            lo = choices[idx-1]
        if op == 5 and idx+1 < len(choices):
            hi = choices[idx+1]
    if op == 6:
        assert pre
        raw = pre
    new = committed[:lo] + raw + committed[hi:]
    assert len(new) <= 1024
    next_cursor = next(n for n in boundaries(new) if n >= lo+len(raw))
    return new, next_cursor, next_cursor, b'', 0

def run(app, stream):
    return sp.run([str(app)],input=stream,capture_output=True,timeout=6)

def assert_result(result, expected, label):
    actual = result.returncode, result.stdout, result.stderr
    assert actual == (0, expected, b''), (label, result.returncode, result.stdout[:80], result.stderr[:200])

def check(steps):
    state = EMPTY
    for step in steps:
        state = model(state, *step)
    predicted = encode(state)
    byte_stream = b''.join(convert(*step) for step in steps)
    scalar_stream = b''.join(pkt(*step) for step in steps)
    for app, stream in ((OLD, byte_stream),(NEW,scalar_stream)):
        assert_result(run(app,stream), predicted, str(app))
    return predicted

def reject(stream):
    result = run(NEW,stream)
    assert (result.returncode,result.stdout,result.stderr) == (1,b'',b''), (stream[:80], result.returncode,result.stdout[:80],result.stderr[:120])

corpus = ['A','Z','English','Project Zero',' ','\r\n','a\u0301','e\u0301','বাংলা','কি','ক্ষ','স্কুল','ক্য','ক','্','খ','গ','ড়','কী','বাংলাদেশ','বঙ্গ','পৃথিবী','১২৩','শ্র','।','৳','\u0995\u09cd\u200d\u09b7','AকিB','👩\u200d💻','🙂','🇮🇳','']
words = [s.encode('utf-8') for s in corpus]
scalars = {raw: scalar_offsets(raw) for raw in words}
stops = {raw: boundaries(raw) for raw in words}
allowed_positions = {raw: [i for i,n in enumerate(scalars[raw]) if n in stops[raw]] for raw in words}

def hand_cases():
    ok = no = 0
    # Every scalar position including the end and the one-past-end position.
    for raw in words:
        for pos in range(len(scalars[raw])+1):
            if pos in allowed_positions[raw]:
                check([(0,raw,pos,0)]); ok += 1
            else:
                reject(pkt(0,raw,pos)); no += 1
    a='Aকি'.encode(); b='বাংলা'.encode(); full='ক্ষ'.encode()
    cases=[
        [], [(1,b'ABC',0,0),(0,b,0,0),(2,b'',0,0)],
        [(1,a,0,0),(0,b,len('বাংলা'),0),(6,b'',0,0)],
        [(1,a,0,0),(4,b'',0,0)],
        [(1,full,0,0),(3,b'',0,0),(5,b'',0,0)],
        [(1,'কষ'.encode(),0,0),(3,b'',3,3),(1,'্'.encode(),0,0)],
        [(1,b'A'+b+b'Z',0,0),(3,b'',1+len(b),1),(0,a,len('Aকি'),0),(6,b'',0,0)],
        [(1,b'A'+b+b'Z',0,0),(3,b'',1,1+len(b)),(0,a,len('Aকি'),0),(6,b'',0,0)],
        [(1,b'a'*1024,0,0)],[(0,b'a'*1024,1024,0),(6,b'',0,0)],
        [(0,('ক'*341+'A').encode(),342,0),(6,b'',0,0)],
        [(0,('🙂'*256).encode(),256,0),(6,b'',0,0)],
        [(0,b'',0,0)], [(2,b'',0,0)]*4096,
        [(0,b'abc',0,0),(0,b'',0,0)],
    ]
    for steps in cases: check(steps); ok += 1
    malformed=[b'x', bytes(15), pkt(1,b'abc')[:-1],pkt(0,b'abc')[:-1],pkt(0,b'a'*1025,1025),
        pkt(0,b'abc',0xffffffff),pkt(0,b'',1),pkt(0,('ক'*341+'A').encode(),343),
        pkt(0,('🙂'*256).encode(),257),pkt(2)*4096+b'x',pkt(2)*4097,pkt(6),pkt(99),
        pkt(1,b'a'*1024)+pkt(1,b'x'),pkt(1,b'a'*1024)+pkt(0,b'x',1)+pkt(6),
        pkt(3,b'',1,0),pkt(1,full)+pkt(3,b'',1,0),pkt(1,full)+pkt(3,b'',3,0),
        struct.pack('<4I',0,0xffffffff,0,0),struct.pack('<4I',0,1024,1024,0),pkt(2,b'ignored')]
    for raw in (b'\0',b'\x80',b'\xc0\xaf',b'\xe0\x80\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xf0\x90',b'a\0b'):
        for a_pos in (0,1,3): malformed.append(pkt(0,raw,a_pos))
        malformed.append(pkt(1,raw))
    # A rejected suffix must discard even earlier plausible state; avoid
    # state-dependent standalone refusals where the prefix may make it valid.
    for stream in malformed:
        reject(stream); no += 1
        if stream not in (pkt(3,b'',1,0),pkt(1,full)+pkt(3,b'',1,0),pkt(1,full)+pkt(3,b'',3,0)):
            reject(pkt(1,b'prior')+stream); no += 1
    print(f'hand/limits: {ok} exact valid stream pairs, {no} refusal streams')
    return ok,no

def random_cases():
    rng = random.Random(30291)
    count = 0
    replay = 0
    for _ in range(80):
        state = EMPTY
        scalar_stream = bytearray()
        byte_stream = bytearray()
        for i in range(125):
            committed,cursor,anchor,pre,pending = state
            op = rng.choice([0,0,0,1,1,2,3,4,5]+([6,6] if pre else []))
            raw = rng.choice(words) if op in (0,1) else b''
            a,b = 0,0
            if op == 0:
                a = rng.choice(allowed_positions[raw])
            elif op == 3:
                a,b = rng.choices(boundaries(committed),k=2)
            step=(op,raw,a,b)
            state=model(state,*step)
            scalar_stream+=pkt(*step)
            byte_stream+=convert(*step)
            count+=1
            if i in (0,7,31,63,95,124):
                expected=encode(state)
                assert_result(run(NEW,bytes(scalar_stream)),expected,'random scalar model')
                assert_result(run(OLD,bytes(byte_stream)),expected,'random byte model')
                replay+=1
    print(f'random: {count} ICU/Python model transitions, {replay} exact native stream pairs including prefixes')
    return count,replay

def render_cases():
    en='Project Zero'.encode(); bn='বাংলা'.encode(); a='Aকি'.encode()
    tests=[[(1,en,0,0),(0,bn,0,0)],[(1,en,0,0),(0,bn,len('বাংলা'),0)],
           [(1,en,0,0),(0,bn,len('বাংলা'),0),(2,b'',0,0)],[(0,bn,0,0),(6,b'',0,0)],
           [(1,a,0,0),(4,b'',0,0)]]
    bitmaps=[]
    for steps in tests:
        check(steps)
        old=run(OLD,b''.join(convert(*step) for step in steps)).stdout
        new=run(NEW,b''.join(pkt(*step) for step in steps)).stdout
        oldbmp=run(CARD,old); newbmp=run(CARD,new)
        assert oldbmp.returncode==newbmp.returncode==0 and not oldbmp.stderr and not newbmp.stderr
        assert oldbmp.stdout==newbmp.stdout
        b=newbmp.stdout
        assert b[:2]==b'BM' and struct.unpack_from('<ii',b,18)==(384,-128) and len(b)==54+384*128*4
        bitmaps.append(b)
    assert bitmaps[0]==bitmaps[1] # renderer exposes text, not preedit caret
    assert bitmaps[0]!=bitmaps[2] and bitmaps[2]!=bitmaps[3] and bitmaps[3]!=bitmaps[4]
    print(f'rendering: {len(bitmaps)} byte-identical baseline/new BMPs; mixed English/Bengali visible state and cancellation')
    return len(bitmaps)

def benchmark():
    en=b'English '; bn='বাংলা'.encode(); wide=('ক'*341+'A').encode()
    cases={
        'mixed-stage-accept': [(1,en,0,0),(0,bn,len('বাংলা'),0),(6,b'',0,0)],
        'scalar-max-1024': [(0,wide,342,0)],
        'repeated-preedit-1000': [(0,bn,len('বাংলা'),0)]*1000,
    }
    rng=random.Random(30292)
    rows=[]
    for name,steps in cases.items():
        state=EMPTY
        for step in steps: state=model(state,*step)
        expected=encode(state)
        old_stream=b''.join(convert(*step) for step in steps)
        new_stream=b''.join(pkt(*step) for step in steps)
        for trial in range(35):
            pair=[('old-byte',OLD,old_stream),('new-scalar',NEW,new_stream)]
            rng.shuffle(pair)
            for mode,app,stream in pair:
                start=time.perf_counter_ns(); result=run(app,stream); elapsed=time.perf_counter_ns()-start
                assert_result(result,expected,f'bench {name}/{mode}')
                if trial>=5: rows.append(dict(case=name,mode=mode,trial=trial-4,wall_ns=elapsed))
    for name in cases:
        for mode in ('old-byte','new-scalar'):
            t=sorted(r['wall_ns']/1e6 for r in rows if r['case']==name and r['mode']==mode)
            assert len(t)==30
            print(f'timing {name}/{mode}: median={statistics.median(t):.3f}ms p95={t[28]:.3f}ms n={len(t)}')
    if len(sys.argv)>3:
        Path(sys.argv[3]).write_text(json.dumps(rows,indent=2)+'\n')
    return len(rows)

try:
    counts=(hand_cases(),random_cases(),render_cases(),benchmark())
    print('PASS consumer semantic/render replay and paired wall benchmark; ICU',version,'counts',counts)
finally:
    close_iter(iterator)
