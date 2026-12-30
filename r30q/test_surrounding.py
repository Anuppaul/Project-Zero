"""Exercise the exact in-window transaction with GTK signals and an independent ICU oracle."""
import ctypes as C
from pathlib import Path
import mmap
import random
import struct
import sys
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk
import window, surrounding
from byte_layout import Image
from build import records, pinned

if not __debug__:
    raise SystemExit('Assertions required')
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'r30p'))
from gtk_oracle import Graphemes
catalog=Path(sys.argv[1])
exe=Path(sys.argv[2]).read_bytes()
a=Image()
surrounding.append(a,records(pinned(catalog,window.CAT))[288][2])
code=a.finish()
assert exe.count(code)==1 and a.labels['erase']==0
mem=mmap.mmap(-1,len(code),prot=3)
mem.write(exe[exe.index(code):exe.index(code)+len(code)])
addr=C.addressof(C.c_char.from_buffer(mem))
assert C.CDLL(None).mprotect(C.c_void_p(addr),C.c_size_t(len(code)),5)==0
erase=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_int32,C.c_int32)(addr)
guard=b'\xb1'*32
def pack(raw,cursor,anchor):
    pre='কি'.encode()
    return struct.pack('<5I1024s1024s',len(raw),cursor,anchor,len(pre),len(pre),raw,pre)

icu=Graphemes()
def oracle(text,pos,anchor,offset,length):
    raw=text.encode()
    c=len(text[:pos].encode())
    original=pack(raw,c,anchor)
    l=pos+offset
    r=l+length
    if not 0<=l<=r<=len(text):
        return 0,original
    ll,rr=len(text[:l].encode()),len(text[:r].encode())
    boundaries=icu.stops(raw)
    if ll not in boundaries or rr not in boundaries:
        return 0,original
    if not length:return 1,original
    new=raw[:ll]+raw[rr:]
    target=c if c<=ll else max(ll,c-(rr-ll))
    caret=next(k for k in icu.stops(new) if k>=target)
    return 1,pack(new,caret,caret)

# An external signal source supplies signed scalar positions. The callback
# passes them directly to the exact shipped native transaction.
context=Gtk.IMContextSimple.new()
state=C.create_string_buffer(2068+64)
ptr=C.byref(state,32)
seen=[]
def emit(ctx,off,n):
    result=erase(ptr,off,n)
    seen.append(result)
    return bool(result)
context.connect('delete-surrounding',emit)
cases=0
def check(text,pos,anchor,offset,n):
    global cases
    raw=text.encode()
    state.raw=guard+pack(raw,len(text[:pos].encode()),anchor)+guard
    expected,body=oracle(text,pos,anchor,offset,n)
    if cases<128 and n>0:
        before=len(seen)
        got=context.delete_surrounding(offset,n)
        assert len(seen)==before+1 and seen[-1]==got
    else:
        got=erase(ptr,offset,n)
    assert got==expected and state.raw==guard+body+guard,(text,pos,anchor,offset,n,got,expected)
    cases+=1
rng=random.Random(30301)
for word in ['AকিB','e\u0301aক্ষি','A\r\nB','aক্ ষ','ক'*341+'a','a'*1024,'']:
    stops=icu.stops(word.encode())
    for pos in sorted(set([0,len(word),len(word.encode()[:rng.choice(stops)].decode())])):
        for offset in [-2**31,-1025,-1024,-3,-2,-1,0,1,2,3,1024,2**31-1]:
            for n in [1,2,3,0,-1,1024,1025,2**31-1]:
                check(word,pos,rng.choice(stops),offset,n)
for _ in range(6000):
    text=''.join(rng.choices(['B','e','\u0301','া','ক','ষ','্','কি','ক্ষি','০',' ','\r','\n'],k=rng.randrange(1,28)))
    data=text.encode()
    boundaries=icu.stops(data)
    pos=len(data[:rng.choice(boundaries)].decode())
    if rng.getrandbits(1):
        l,r=sorted(rng.choices(boundaries,k=2))
        offset=len(data[:l].decode())-pos
        n=len(data[l:r].decode())
    else:
        offset=rng.randrange(-len(text)-1,len(text)+2)
        n=rng.randrange(1,9)
    check(text,pos,rng.choice(boundaries),offset,n)
for field in range(5):
    bad=bytearray(pack(b'ab',1,1))
    struct.pack_into('<I',bad,4*field,1025)
    state.raw=guard+bad+guard
    assert erase(ptr,-1,1)==0 and state.raw==guard+bad+guard
assert not erase(None,0,1)
print('PASS',cases,'surrounding checks, including',len(seen),'GTK signal calls,',sum(seen),'accepted, 5 corrupt states and null refused')
icu.close()
mem.close()
