#!/usr/bin/env python3
"""External native ABI replay of R30-D through R30-F, using only the R30-R catalog.

Contracts and original regression vectors live in r30{da,db,dc,dd,e,f} at
0e2aa0c2a8038b77113f492ec5bd5a1fb72a4402. No historical builders are imported.
The 210 return follows r30da/test.py (widget count). r30da/README.md at the pinned baseline says
pixel count. This is an explicit documentation discrepancy.
"""
import ctypes as C
import hashlib
import json
import mmap
import platform
import struct
import sys
import time
from pathlib import Path

PIN = "91206a80e095ed5470e00e6614a7751cf58aa7bb8b9d2d546f16aae1ae199898"
P, U, Q = C.c_void_p, C.c_uint32, C.c_uint64
ABI = {
    181: (P,Q,P,Q,P,Q), 182: (P,Q,P,Q,P,Q),
    209: (P,Q,P,P,Q), 210: (P,Q,P,Q,Q,Q),
    211: (U,U,U,U,U), 212: (P,Q,P,Q),
    213: (U,U,U), 214: (P,U,P,Q), 215: (P,Q,P,P,Q,P), 216: (U,U,U),
    217: (C.c_int32,U,U), 218: (P,Q,P,Q),
    219: (P,U,U,U), 220: (P,U,U), 221: (U,U,U,U,U,U),
    222: (U,U,U,P), 223: (U,U,U), 224: (U,U,U),
}
functions, assets, pages, digests = {}, {}, [], {}
counts = {i: dict(valid=0, refused=0) for i in range(209,225)}


def load(path):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError("expected pinned R30-R expanded.pzc")
    magic, version, n, length, reserved = struct.unpack_from("<8s4I", data)
    assert (magic, version, n, reserved) == (b"PZCAT01\0",1,170,0)
    offset = 24 + n*56
    assert offset + length == len(data)
    seen = set()
    for i in range(n):
        k, ver, size, align, mode, res, digest = struct.unpack_from("<6I32s", data, 24+56*i)
        body = data[offset:offset+size]
        offset += size
        assert k not in seen and ver == 1 and size and mode in (0,1) and not res
        assert hashlib.sha256(body).digest() == digest
        seen.add(k)
        if k not in ABI and k not in (133,177,178):
            continue
        digests[k] = digest.hex()
        assert mode == int(k not in ABI) and align == 16
        mem = mmap.mmap(-1, size, flags=mmap.MAP_PRIVATE, prot=mmap.PROT_READ | mmap.PROT_WRITE)
        mem.write(body)
        pages.append(mem)
        addr = C.addressof(C.c_char.from_buffer(mem))
        prot = mmap.PROT_READ | (0 if mode else mmap.PROT_EXEC)
        assert addr % align == 0 and C.CDLL(None).mprotect(P(addr), Q(size), prot) == 0
        if mode:
            assets[k] = (addr, size)
        else:
            functions[k] = C.CFUNCTYPE(C.c_int64, *ABI[k])(addr)
    assert offset == len(data) and functions.keys() == ABI.keys() and assets.keys() == {133,177,178}


def check(k, expected, *args):
    got = functions[k](*args)
    assert got == expected, (k, got, expected, args)
    # Valid negative results include a hit-test miss and the traversal/action tags.
    counts[k]["refused" if expected in (-22,-28,-84) else "valid"] += 1
    return got


def words(seq):
    return (U*len(seq))(*seq)


class Buffer:
    """Check output words and both end guards, including on negative returns."""
    def __init__(self, seq):
        self.array = words([0xBAADF00D, *seq, 0xCAFEBABE])
        self.ptr = C.byref(self.array, 4)

    def expect(self, seq):
        expected = [0xBAADF00D, *seq, 0xCAFEBABE]
        assert len(expected) == len(self.array)
        mismatch = next(((i-1, a, b) for i,(a,b) in enumerate(zip(self.array, expected)) if a != b), None)
        assert mismatch is None, mismatch


def controls():
    # Button partly occluded by a disabled button. A passive label covers both.
    scene = [
        [7,0,0,0,80,50,0,0], [1,0,4,4,17,9,0,0], [1,1,15,4,10,9,0,0],
        [0,0,4,4,21,9,0,0], [2,0,28,4,9,9,0,0], [3,0,40,4,10,10,1,7],
        [3,0,54,4,10,10,0,7], [4,0,4,18,20,10,1,0],
        [5,0,30,18,31,10,0,100], [6,1,4,31,57,10,3,5],
    ]
    def flat():
        return [v for row in scene for v in row]

    def step(event, action=0, changes=()):
        prev = flat()
        target = Buffer(prev)
        ev = words(event)
        check(209, action, target.ptr,len(scene),ev,None,0)
        target.expect(prev)
        check(209, action, target.ptr,len(scene),ev,target.ptr,len(scene))
        for i, field, value in changes:
            scene[i][field] = value
        target.expect(flat())

    step((0,0,0))
    step((1,16,6))
    step((1,5,5), changes=[(1,1,6)])
    step((4,1,0))
    step((2,17,5), changes=[(1,1,2)])
    step((4,3,0), 0x10002)
    step((4,1,0), changes=[(1,1,0),(4,1,2)])
    step((4,4,0), 0x20005, [(4,6,1)])
    step((1,56,8), changes=[(4,1,0),(6,1,6)])
    step((2,56,8), 0x20007, [(6,1,2),(5,6,0),(6,6,1)])
    step((4,1,0), changes=[(6,1,0),(7,1,2)])
    step((4,3,0), 0x20008, [(7,6,0)])
    step((1,47,22), 0x20009, [(7,1,0),(8,1,6),(8,6,56)])
    step((3,65535,0), 0x20009, [(8,6,100)])
    step((5,0,0), changes=[(8,1,2)])
    step((4,5,0), 0x20009, [(8,6,99)])
    step((4,7,0), 0x20009, [(8,6,0)])
    step((4,8,0), 0x20009, [(8,6,100)])
    step((4,2,0), changes=[(8,1,0),(7,1,2)])

    # Independent per-pixel rounded geometry for this exact scene.
    def box(frame, kind, x, y, w, h, color):
        r = min(w,h) // (2 if kind in (3,4) else 4)
        for j in range(h):
            for i in range(w):
                dx = max(0, r-min(i,w-1-i))
                dy = max(0, r-min(j,h-1-j))
                if dx*dx + dy*dy <= r*r:
                    frame[x+i+(y+j)*80] = color

    bg = [0xFEED]*4000
    for alias in (False,True):
        init = bg.copy()
        if alias:
            init[:len(flat())] = flat()
        frame = init.copy()
        colors = [0xfffaf7,0xdae8f3,0xc8c8c8,None,0xa075ad,0xdae8f3,0xa075ad,0xe0a0b8,0xd0d8e2,0xc8c8c8]
        for (kind,_,x,y,w,h,_,_), color in zip(scene, colors):
            if color is not None:
                box(frame,kind,x,y,w,h,color)
        box(frame,2,30,6,4,4,0xffffff)
        box(frame,3,56,6,5,5,0xffffff)
        box(frame,4,5,20,5,5,0xffffff)
        box(frame,5,30,18,31,10,0xb877aa)
        box(frame,6,4,31,34,10,0xa8a8a8)
        out = Buffer(init)
        check(210,len(scene),out.ptr,4000,out.ptr if alias else words(flat()),len(scene),80,50)
        out.expect(frame)

    out = Buffer(bg)
    for index, value in [(0,8),(1,4),(4,0),(8*5+6,1),(8*8+7,0),(8*9+6,6)]:
        bad = flat()
        bad[index] = value
        check(209,-22,words(bad),len(scene),words([0,0,0]),out.ptr,len(scene))
        out.expect(bg)
        check(210,-22,out.ptr,4000,words(bad),len(scene),80,50)
        out.expect(bg)
    for event in [(6,0,0),(1,65536,0),(4,9,0),(5,1,0)]:
        check(209,-22,words(flat()),len(scene),words(event),out.ptr,len(scene))
        out.expect(bg)
    check(209,-28,words(flat()),len(scene),words([0,0,0]),out.ptr,len(scene)-1)
    out.expect(bg)
    for n,w,h in [(3999,80,50),(4000,50,80),(4000,0,50)]:
        check(210,-22,out.ptr,n,words(flat()),len(scene),w,h)
        out.expect(bg)


def chart_frame(desc, initial):
    w,h,n,limit,mode,sel,plain,accent,*samples = desc
    result = initial.copy()
    # Invert the hit regions by ceiling division. Integer DDA truncates toward zero.
    first = [(j*w+n-1)//n for j in range(n+1)]
    y = [(limit-v)*(h-1)//limit + bool(((limit-v)*(h-1)) % limit) for v in samples]
    for i in range(n):
        color = accent if i == sel else plain
        if mode == 0:
            for row in range(y[i],h):
                start, end = first[i]+w*row, first[i+1]+w*row
                result[start:end] = [color]*(end-start)
        elif i == 0:
            result[w*y[0]] = color
        else:
            dx,dy = first[i]-first[i-1], y[i]-y[i-1]
            steps = max(dx,abs(dy))
            for j in range(steps+1):
                x = first[i-1] + j*dx//steps
                row = y[i-1] + (1 if dy>=0 else -1)*(j*abs(dy)//steps)
                result[w*row+x] = color
    if mode:
        result[w*y[sel]+first[sel]] = accent
    return result


def charts():
    for w,n in [(1,1),(17,3),(36,7),(256,256),(1024,255)]:
        for i in range(n):
            for op, expected in [(0,i),(2,max(0,i-1)),(3,min(n-1,i+1)),(4,0),(5,n-1)]:
                check(211,expected,n,i,w,op,0)
        for x in range(w):
            check(211,x*n//w,n,n//2,w,1,x)
    for args in [(0,0,1,0,0),(257,0,257,0,0),(2,2,3,1,0),(2,1,1,0,0),(1,0,1025,0,0),
                 (2,1,6,6,0),(2,1,6,1,6),(2,1,6,2,1)]:
        check(211,-22,*args)
    for w,h,limit,values in [(1,1,1,[0]),(17,13,5,[5,0,4,2,1]),(37,1,1,[0,1,0]),
                             (13,31,0xffffffff,[0,1,0x80000000,0xffffffff,0]),
                             (1024,11,255,list(range(256))),(3,1024,1,[0,1,0])]:
        for mode in (0,1):
            n = len(values)
            for sel in sorted({0,n//2,n-1}):
                desc = [w,h,n,limit,mode,sel,0x231345,0xacf812,*values]
                for alias in ([False,True] if len(desc)<=w*h else [False]):
                    init = [0x777777]*(w*h)
                    if alias:
                        init[:len(desc)] = desc
                    out = Buffer(init)
                    check(212,w*h,out.ptr,w*h,out.ptr if alias else words(desc),len(desc))
                    out.expect(chart_frame(desc,init))
    desc = [9,8,3,4,0,2,7,8,0,2,4]
    bg = [0x123456]*72
    out = Buffer(bg)
    for index, value in enumerate([0,1025,0,0,2,3,1<<24,1<<24,5,5,5]):
        bad = desc.copy()
        bad[index] = value
        check(212,-22,out.ptr,72,words(bad),len(bad))
        out.expect(bg)
    for n,size in [(71,11),(72,10),(72,12),(72,2**64-1)]:
        check(212,-22,out.ptr,n,words(desc+[0]),size)
        out.expect(bg)


def traversal():
    for mask in (1, 1<<31, 0x80000001, 0x121110a8, 0x55555555, 0xffffffff):
        order = [i for i in range(32) if mask & (1<<i)]
        for i in range(32):
            for reverse in (0,1):
                target = -22
                if i in order:
                    step = -1 if reverse else 1
                    target = order[(order.index(i)+step) % len(order)]
                check(213,target,mask,i,reverse)
    for args in [(0,0,0),(1,32,0),(1,0,2)]:
        check(213,-22,*args)

    # Resolve the packed action directly, without asking the delegated mapper.
    def insertion(s):
        raw = s.encode()
        return 6 | len(raw)<<16 | int.from_bytes(raw,"little")<<32

    keys = [*range(32,127), *range(0x1000980,0x1000a00), 0xff09,0xfe20,0xff0d,0xff8d,
            0xff08,0xffff,0xff50,0xff51,0xff52,0xff53,0xff54,0xff57]
    moves = {0xff51:1,0xff53:2,0xff50:3,0xff57:4,0xff52:12,0xff54:13}
    shortcuts = dict(zip(map(ord,"acxv"), (5,9,10,11)))
    for sym in keys:
        for mods in (0,1,2,4,5,8,16,32,64,128,255):
            for role in (0,1):
                if sym == 0xff09:
                    expected = -2 if mods & 1 else -1
                elif sym == 0xfe20:
                    expected = -2
                elif role:
                    expected = -3 if sym in (32,0xff0d,0xff8d) else 0
                elif mods & 0xe8:
                    expected = 0
                elif mods & 4:
                    expected = shortcuts.get(sym|32,0)
                elif sym in moves:
                    expected = moves[sym] | (mods & 1)<<8
                elif 32 <= sym <= 126:
                    expected = insertion(chr(sym))
                elif 0x1000980 <= sym < 0x1000a00:
                    expected = insertion(chr(sym-0x1000000))
                elif sym in (0xff0d,0xff8d):
                    expected = insertion("\n")
                else:
                    expected = {0xff08:7,0xffff:8}.get(sym,0)
                check(216,expected,sym,mods,role)
    for sym, action in zip("acxv", (5,9,10,11)):
        check(216,action,ord(sym),4,0)
    for sym, action in [(0xff51,1),(0xff53,2),(0xff50,3),(0xff57,4),(0xff52,12),(0xff54,13)]:
        check(216,action|256,sym,1,0)
    for sym in (32,0xff09,0x1000995):
        check(216,-22,sym,0,2)


def palettes():
    roles = {
        0xfffaf7:1,0xd0d8e2:6,0xa075ad:4,0xdae8f3:6,0xe0a0b8:5,
        0x986288:4,0xc8c8c8:2,0xa8a8a8:7,0xb877aa:4,0xeeeeee:6,0xffffff:1,
    }
    # Include palette colors that are themselves replacement keys.
    banks = [0x10010*i for i in range(8)] + list(roles)[2:10]
    for bank in (0,1):
        expected = banks[8*bank:8*bank+8]
        for offset in range(9):
            buf = Buffer(banks)
            check(214,8,buf.ptr,bank,C.byref(buf.array,4+4*offset),8)
            buf.expect(banks[:offset]+expected+banks[offset+8:])
        palette = Buffer([0]*8)
        check(214,8,words(banks),bank,palette.ptr,8)
        palette.expect(expected)
        for alias in (False,True):
            src = [*expected,*roles,0xabcdef,0xffffffff,*reversed(roles)]
            surface = Buffer(src)
            check(218,len(src),surface.ptr,len(src),surface.ptr if alias else palette.ptr,8)
            surface.expect([expected[roles[c]] if c in roles else c for c in src])
            palette.expect(expected)
    bg = list(roles)
    out = Buffer(bg)
    for i in range(16):
        bad = banks.copy()
        bad[i] |= 1<<24
        check(214,-22,words(bad),i//8,out.ptr,8)
        out.expect(bg)
        check(218,-22,out.ptr,len(bg),words(bad[8*(i//8):]),8)
        out.expect(bg)
    for bank,size in [(2,8),(1,7),(0,9)]:
        check(214,-22,words(banks),bank,out.ptr,size)
        out.expect(bg)
    for n,size in [(0,8),(1048577,8),(11,7),(11,9)]:
        check(218,-22,out.ptr,n,words(banks),size)
        out.expect(bg)


def paint_label(atlas, glyphs, w, h, x, y, ink, opacity, initial):
    # Independent A8 coverage, bearings and RGBX channel arithmetic from
    # r30cc and r30cp. Glyph IDs and positions are supplied by native 181.
    def offset(unit):
        # A 32-pixel em and a 1000-unit font give an exact 4/125 ratio.
        return (unit*4+62)//125
    pen = 0
    output = initial.copy()
    for gid,advance,dx,dy,_,_ in struct.iter_unpack("<IiiiII",glyphs):
        start,gw,gh,bx,by,size = struct.unpack_from("<IHHhhI",atlas,16+16*gid)
        left = x + bx + offset(pen+dx)
        top = y + by - offset(dy)
        assert 0 <= left <= w-gw and 0 <= top <= h-gh and size == gw*gh
        for i,value in enumerate(atlas[start:start+size]):
            alpha = (value + int(value>=128))*opacity//256
            pos = (top+i//gw)*w + left + i%gw
            old = output[pos]
            color = 0
            for shift in range(0,32,8):
                a,b = (old>>shift)&255, (ink>>shift)&255
                color |= (a + (b-a)*alpha//256) << shift
            output[pos] = color
        pen += advance
    return pen, output


def labels():
    # Composition oracle uses 181/182 independently. Test translation and NFC/NFD
    # invariance separately so identical errors in nested routines can be detected.
    shape, raster = functions[181], functions[182]
    atlas = C.string_at(*assets[178])
    ctx = struct.pack("<4Q",*assets[177],*assets[133])
    glyphs = C.create_string_buffer(768*24)
    w,h,bg = 384,96,0x102030
    n = w*h
    init = [bg]*n
    frames = {}
    for text in ("AV", "কি", "ক্ষ", "বাংলা", "Aকি", "Hello বাংলা", "ö", "o\u0308"):
        raw = text.encode()
        count = shape(raw,len(raw),ctx,len(ctx),glyphs,768)
        assert 0 < count <= 768
        for dx,dy,opacity in ((0,0,256),(11,7,256),(0,0,127),(0,0,0)):
            args = (w,h,8+dx,44+dy,0xfce4cb,opacity)
            cmd = struct.pack("<6I3Q",*args,*assets[178],0)
            expected, frame = paint_label(atlas,glyphs.raw[:count*24],*args,init)
            reference = Buffer(init)
            assert expected > 0 and raster(reference.ptr,n,cmd,len(cmd),glyphs,count) == expected
            reference.expect(frame)
            actual = Buffer(init)
            check(215,expected,actual.ptr,n,cmd,raw,len(raw),ctx)
            actual.expect(frame)
            if opacity == 256:
                pixels = {(i%w-dx,i//w-dy):v for i,v in enumerate(actual.array[1:-1]) if v != bg}
                assert pixels and pixels == frames.setdefault(text,pixels)
    assert frames["ö"] == frames["o\u0308"]
    assert len({frozenset(p.items()) for p in frames.values()}) == len(frames)-1
    out = Buffer(init)
    for raw,err in [(b"",-22),(b"A\nB",-22),(b"x"*257,-22),(b"x"*256,-28),
                    (b"\xff",-84),(b"\xc0\x80",-84),(b"\xe0\xa6",-84)]:
        check(215,err,out.ptr,n,cmd,raw,len(raw),ctx)
        out.expect(init)
    for args in [(n-1,cmd,b"A",ctx),(n,None,b"A",ctx),(n,cmd,None,ctx),(n,cmd,b"A",None)]:
        size,command,data,context = args
        check(215,-22,out.ptr,size,command,data,1,context)
        out.expect(init)


def coordinates():
    for shown,design in [(1,1),(1,1024),(377,640),(768,544),(65535,1024)]:
        for x in [-2**31,-1,0,1,shown//2,shown-1,shown,shown+1,2**31-1]:
            check(217,min(shown,max(0,x))*design//shown,x,shown,design)
    for shown,design in [(0,1),(65536,1),(1,0),(1,1025)]:
        check(217,-22,0,shown,design)
    for x0,y0,w,h,cols,rows in [(3,7,17,9,4,5),(0,0,1,1,1,1),
                                (0,0,65535,65535,65535,65535),(0xfffffffd,0xfffffffe,2,1,4,4)]:
        def edges(start,step,count):
            end = start + step*count
            points = (start-1,start,start+step-1,start+step,end-1,end,0xffffffff)
            return sorted({p for p in points if 0<=p<=0xffffffff})
        for x in edges(x0,w,cols):
            for y in edges(y0,h,rows):
                c,r = (x-x0)//w, (y-y0)//h
                expected = (r<<16 | c) if 0<=c<cols and 0<=r<rows else -1
                check(221,expected,x,y,x0,y0,h<<16|w,rows<<16|cols)
    for size,count in [(0,65537),(1,65537),(65536,65537),(65537,1),(65537,65536)]:
        check(221,-22,0,0,0,0,size,count)


def update(k, before, args, after, result):
    state = Buffer(before)
    check(k,result,state.ptr,*args)
    state.expect(after)


def grid():
    # Enumerate small views and edge positions of the largest legal model.
    for n,visible,cols in [(1,1,1),(4,1,3),(4,3,3),(4,4,2),(65536,3,256),(65536,65536,256)]:
        for top in sorted({0,(n-visible)//2,n-visible}):
            for offset in sorted({0,visible//2,visible-1}):
                for col in sorted({0,cols//2,cols-1}):
                    row = top + offset
                    initial = [n,visible,cols,row,col,top]
                    for op in range(12):
                        r,c,t = row,col,top
                        a=b=0
                        if op == 9:
                            a,b = visible-1-offset,cols-1-col
                            r,c = top+a,b
                        elif op >= 10:
                            t = min(n-visible,max(0,top+(-1 if op==10 else 1)))
                            r = min(t+visible-1,max(t,r))
                        else:
                            target = [row,row-1,row+1,row,row,0,n-1,row-visible,row+visible][op]
                            r = min(n-1,max(0,target))
                            c = min(cols-1,max(0,col+{3:-1,4:1}.get(op,0)))
                            if r < top:
                                t = r
                            elif r >= top+visible:
                                t = r-visible+1
                        update(219,initial,(op,a,b),[n,visible,cols,r,c,t],r)
    initial = [20,4,3,12,1,10]
    for field,bad in [(0,0),(0,65537),(1,0),(1,21),(2,0),(2,257),(3,9),(3,14),(4,3),(5,17)]:
        src = initial.copy()
        src[field] = bad
        update(219,src,(0,0,0),src,-22)
    for args in [(12,0,0),(1,1,0),(3,0,1),(9,4,0),(9,0,3)]:
        update(219,initial,args,initial,-22)
    check(219,-22,None,0,0,0)


def choice():
    for n in (1,2,5,256):
        indexes = range(n) if n < 256 else [0,1,127,254,255]
        for committed in indexes:
            closed = [n,committed,0,committed]
            update(220,closed,(1,0),[n,committed,1,committed],0)
            for op in (0,2,3,4,5,7):
                update(220,closed,(op,0),closed,-22)
            for cursor in indexes:
                opened = [n,committed,1,cursor]
                update(220,opened,(1,0),opened,-22)
                for op,delta in [(2,-1),(3,1)]:
                    update(220,opened,(op,0),[n,committed,1,(cursor+delta)%n],0)
                accepted = [n,cursor,0,cursor]
                update(220,opened,(4,0),accepted,cursor+1)
                update(220,opened,(5,0),closed,0)
                update(220,closed,(6,cursor),accepted,cursor+1)
                index = (cursor+1)%n
                update(220,opened,(6,index),[n,index,0,index],index+1)
    for src in [[0,0,0,0],[257,0,0,0],[3,3,1,0],[3,0,2,0],[3,0,0,1],[3,0,1,3]]:
        update(220,src,(6,0),src,-22)
    for args in [(2,1),(4,1),(6,3),(7,0)]:
        src = [3,1,1,2]
        update(220,src,args,src,-22)
    check(220,-22,None,1,0)


def responsive():
    initial = [0x87654321]*4
    rect = Buffer(initial)
    for width in range(240,769):
        cols = 4 if width >= 704 else 2 if width >= 400 else 1
        for height in (320,543,768):
            dx,dy = (width-24)//cols, (height-72)//(4//cols)
            for idx in range(4):
                row,col = divmod(idx,cols)
                check(222,cols,width,height,idx,rect.ptr)
                rect.expect([18+col*dx,78+row*dy,dx-12,dy-12])
    rect = Buffer(initial)
    for args in [(239,320,0),(769,320,0),(400,319,0),(400,769,0),(400,320,4)]:
        check(222,-22,*args,rect.ptr)
        rect.expect(initial)
    check(222,-22,400,320,0,None)
    for cols in (1,2,4):
        for idx in range(4):
            row,col = divmod(idx,cols)
            for direction,(dx,dy) in enumerate([(-1,0),(1,0),(0,-1),(0,1)]):
                x = max(0,min(cols-1,col+dx))
                y = max(0,min(4//cols-1,row+dy))
                check(223,y*cols+x,idx,cols,direction)
    for args in [(4,1,0),(0,0,0),(0,3,0),(0,2,4)]:
        check(223,-22,*args)
    # AT-SPI enabled, focusable, sensitive, showing, visible and checkable.
    base = sum(1<<bit for bit in (8,11,24,25,30,41))
    for mask in range(16):
        for focus in range(4):
            for node in range(4):
                state = base
                if node == focus:
                    state |= 1<<12
                if mask & (1<<node):
                    state |= 1<<4
                check(224,state,mask,focus,node)
    for args in [(16,0,0),(0,4,0),(0,0,4)]:
        check(224,-22,*args)


def main():
    if len(sys.argv) not in (2,3) or not __debug__:
        raise SystemExit("Use python3 -B test_widgets.py r30r/expanded.pzc [RESULT_JSON] with assertions enabled")
    if sys.platform != "linux" or platform.machine() != "x86_64" or C.sizeof(P) != 8:
        raise SystemExit("Requires Linux x86-64")
    if len(sys.argv) == 3 and Path(sys.argv[2]).exists() and Path(sys.argv[2]).samefile(sys.argv[1]):
        raise SystemExit("Result file must differ from the catalog")
    load(sys.argv[1])
    start = time.monotonic()
    for run in (controls, charts, traversal, palettes, labels, coordinates, grid, choice, responsive):
        run()
    assert all(c["valid"] and c["refused"] for c in counts.values())
    valid = sum(c["valid"] for c in counts.values())
    refused = sum(c["refused"] for c in counts.values())
    rows = [dict(id=k, native_calls=c["valid"]+c["refused"], checks=c["valid"]+c["refused"],
                 mode="RX", sha256=digests[k], **c) for k,c in counts.items()]
    result = dict(catalog_sha256=PIN, record_count=len(rows), callable_ids=sorted(counts),
                  read_only_data_ids=[], reference_ids=[133,177,178,181,182],
                  checked_call_count=valid+refused, oracle_check_count=valid+refused,
                  valid=valid, refused=refused, rows=rows, wall_s=round(time.monotonic()-start,3),
                  note="210 returns widget count per r30da/test.py, differing from R30-R r30da/README.md")
    report = json.dumps(result,indent=2)
    print(report)
    if len(sys.argv) == 3:
        Path(sys.argv[2]).write_text(report+"\n")


if __name__ == "__main__":
    main()
