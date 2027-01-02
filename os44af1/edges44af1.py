"""External branch placement for explicit x86 rel8 and rel32 alternatives.
Only recorded label references participate. Embedded byte strings stay opaque.
"""
from bisect import bisect_right
from contextlib import contextmanager
from unittest.mock import patch
from layout44af1 import Bytes,struct

ORIGIN=Bytes.l.__globals__['TEXT']
wide=Bytes.r
near={'e9':'eb','0f80':'70','0f81':'71','0f82':'72','0f83':'73',
      '0f84':'74','0f85':'75','0f86':'76','0f87':'77','0f88':'78',
      '0f89':'79','0f8c':'7c','0f8d':'7d','0f8e':'7e','0f8f':'7f'}

def edge(a,op,label):
    count=len(a.fix)
    wide(a,op,label)
    if len(a.fix)>count and op in near:
        a.__dict__.setdefault('choices',{})[a.fix[-1][0]]=op

def place(a):
    labels={name:x-ORIGIN for name,x in a.labels.items()}
    cut={}
    while True:
        ends=sorted(cut)
        delta=[0]
        for x in ends:delta.append(delta[-1]+cut[x])
        def pos(old):return old-delta[bisect_right(ends,old)]
        for off,name in a.fix:
            op=getattr(a,'choices',{}).get(off)
            if not op or off+4 in cut:continue
            saved=len(op)//2+2
            disp=pos(labels[name])-pos(off+4)
            if disp<0:disp+=saved
            if -128<=disp<=127:cut[off+4]=saved
        if len(ends)==len(cut):break
    out=bytearray()
    cursor=0
    for off,name in a.fix:
        target=pos(labels[name])
        displacement=target-pos(off+4)
        if off+4 in cut:
            op=a.choices[off]
            start=off-len(op)//2
            assert start>=cursor and a.raw[start:off]==bytes.fromhex(op)
            out.extend(a.raw[cursor:start]+bytes.fromhex(near[op])+struct.pack('b',displacement))
        else:
            assert off>=cursor
            out.extend(a.raw[cursor:off]+struct.pack('<i',displacement))
        cursor=off+4
        assert len(out)==pos(cursor)
    out.extend(a.raw[cursor:])
    for off,name in a.fix:
        pc=pos(off+4)
        n=1 if off+4 in cut else 4
        assert pc+int.from_bytes(out[pc-n:pc],'little',signed=True)==pos(labels[name])
    a.rel32=[(pos(off+4)-4,pos(labels[name])) for off,name in a.fix if off+4 not in cut]
    a.labels={name:ORIGIN+pos(x) for name,x in labels.items()}
    return bytes(out)

@contextmanager
def compact():
    with patch.object(Bytes,'r',edge),patch.object(Bytes,'finish',place):
        yield
