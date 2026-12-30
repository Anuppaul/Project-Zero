"""External ICU extended-grapheme oracle, native composition ABI and ELF checks."""
import ctypes as C
import ctypes.util
import mmap
from pathlib import Path
import random
import struct
import subprocess
import sys

D=Path(sys.argv[1])
P,U,Q,I=C.c_void_p,C.c_uint32,C.c_uint64,C.c_int32
raw=(D/'287.bin').read_bytes()
buf=mmap.mmap(-1,len(raw),prot=3);buf.write(raw)
addr=C.addressof(C.c_char.from_buffer(buf))
assert C.CDLL(None).mprotect(P(addr),Q(len(raw)),5)==0
ime=C.CFUNCTYPE(C.c_int64,P,U,P,Q,U,U)(addr)

# ICU UText reports native UTF-8 byte offsets directly, including supplementary characters.
soname=ctypes.util.find_library('icuuc')
icu=C.CDLL(soname)
version=soname.split('.')[-1]
def api(name,restype,*args):
    fn=getattr(icu,name+'_'+version)
    fn.argtypes=args;fn.restype=restype;return fn
open_text=api('utext_openUTF8',P,P,P,C.c_int64,P)
close_text=api('utext_close',P,P)
open_iter=api('ubrk_open',P,I,C.c_char_p,P,I,P)
close_iter=api('ubrk_close',None,P)
assign=api('ubrk_setUText',None,P,P,P)
first=api('ubrk_first',I,P)
advance=api('ubrk_next',I,P)
status=I()
iterator=open_iter(0,b'root',None,0,C.byref(status))
assert iterator and status.value<=0

def stops(data):
    status=I()
    text=open_text(None,data,len(data),C.byref(status))
    assert text and status.value<=0
    try:
        assign(iterator,text,C.byref(status));assert status.value<=0
        stop=first(iterator);result=[]
        while stop!=-1:
            result.append(stop);stop=advance(iterator)
        assert result[0]==0 and result[-1]==len(data)
        return result
    finally:close_text(text)

def encode(s=b'',cursor=0,anchor=0,pre=b'',pending=0):
    return struct.pack('<5I1024s1024s',len(s),cursor,anchor,len(pre),pending,s,pre)

def model(previous,op,txt=b'',a=0,b=0):
    s,c,k,p,t=previous
    if op==0:return s,c,k,txt,a
    if op==2:return s,c,k,b'',0
    if op==3:return s,a,b,b'',0
    l,r=sorted((c,k))
    if op in (4,5) and l==r:
        offsets=stops(s);idx=offsets.index(l)
        if op==4 and idx:l=offsets[idx-1]
        elif op==5 and idx+1<len(offsets):r=offsets[idx+1]
    if op==6:txt=p
    new=s[:l]+txt+s[r:]
    cursor=next(i for i in stops(new) if i>=l+len(txt))
    return new,cursor,cursor,b'',0

def packet(op,txt=b'',a=0,b=0):
    return struct.pack('<4I',op,len(txt),a,b)+txt

def cli(stream,expected=None):
    got=subprocess.run([D/'ime-edit'],input=stream,capture_output=True,timeout=4)
    assert (got.returncode,got.stdout)==((1,b'') if expected is None else (0,expected)),(stream[:48],got.returncode,got.stdout[:24])

def refuse(state,op,txt=b'',a=0,b=0):
    z=C.create_string_buffer(state)
    assert ime(z,op,txt,len(txt),a,b)==-22
    assert z.raw==state+b'\0'

def run():
    rng=random.Random(287)
    words=['A','B','Z',' ','\r\n','a\u0301','বাংলা','ক্ষ','স্কুল','ক্য','\u0995\u09cd\u200d\u09b7','ক','্','খ','গ','ড়','কী','বাংলাদেশ','বঙ্গ','পৃথিবী','১২৩','শ্র','।']
    corpus=[w.encode() for w in words]
    for n in range(40):
        expected=(b'',0,0,b'',0)
        data=C.create_string_buffer(2068);stream=bytearray()
        for _ in range(100):
            offsets=stops(expected[0]);op=rng.choice([0,0,1,1,1,2,3,4,5,6] if expected[3] else [0,0,1,1,1,2,3,4,5])
            txt=rng.choice(corpus) if op<=1 else b''
            a=rng.choice(stops(txt)) if op==0 else rng.choice(offsets) if op==3 else 0
            b=rng.choice(offsets) if op==3 else 0
            expected=model(expected,op,txt,a,b)
            assert len(expected[0])<=1024
            assert ime(data,op,txt or None,len(txt),a,b)==len(expected[0]),(op,txt,a,b,expected)
            assert data.raw==encode(*expected),(op,txt,a,b,expected,data.raw[:128])
            stream+=packet(op,txt,a,b)
        cli(stream,data.raw)
    for txt in corpus:
        allowed=stops(txt)
        for i in range(len(txt)+1):
            s=encode(txt)
            if i in allowed:
                cli(packet(1,txt)+packet(3,b'',i,i),encode(txt,i,i))
            else:
                refuse(s,3,b'',i,0);refuse(s,3,b'',0,i);refuse(encode(),0,txt,i)
    # Inserting virama between bases joins them. The post-edit caret advances past both.
    full='ক্ষ'.encode()
    cli(packet(1,'কষ'.encode())+packet(3,b'',3,3)+packet(1,'্'.encode()),encode(full,9,9))
    cli(packet(0,full,9)+packet(6)+packet(4),encode())
    cli(packet(0,full,0)+packet(2),encode())
    cli(packet(1,full)+packet(3)+packet(5),encode())
    cli(packet(1,b'a'*1024),encode(b'a'*1024,1024,1024))
    cli(packet(0,b'b'*1024,1024)+packet(6),encode(b'b'*1024,1024,1024))
    cli(packet(2)*4096,encode())
    refuse(encode(b'a'*1024,1024,1024),1,b'b')
    refuse(encode(b'a'*1024,1024,1024,b'x',1),6)
    refuse(encode(b'a',3,0),1,b'b')
    refuse(encode(full,3,0),2)
    refuse(encode(pre=full,pending=6),2)
    refuse(encode(b'\0'),1,b'b')
    refuse(encode(),6)
    refuse(encode(),7)
    refuse(encode(),2,b'abc')
    refuse(encode(),1,b'a'*1025)
    refuse(struct.pack('<I',1025)+bytes(2064),2)
    assert ime(None,2,None,0,0,0)==ime(2**64-1,1,None,0,0,0)==-22
    z=C.create_string_buffer(2068)
    assert ime(z,0,None,1,0,0)==ime(z,1,2**64-1,10,0,0)==-22
    assert z.raw==bytes(2068)
    assert ime(z,1,b'ABC',3,0,0)==3 and ime(z,1,C.byref(z,20),3,0,0)==6
    assert z.raw==encode(b'ABCABC',6,6)
    for bad in (b'\x00',b'\x80',b'\xc0\xaf',b'\xe0\x80\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xf0\x90'):
        refuse(encode(),1,bad);refuse(encode(),0,bad)
        refuse(encode(bad),2);refuse(encode(pre=bad),2)
        cli(packet(1,bad))
    for bad in [b'x',packet(1,b'abc')[:-1],packet(1,b'a'*1025),packet(2)*4096+b'!',packet(6),packet(99)]:
        cli(bad)
    print('C: ICU',version,'agreed on 4,000 composition transitions and 40 stream replays. Bengali cluster boundaries, cursor snapping, capacity, aliasing and invalid input checks passed.')

try:run()
finally:close_iter(iterator)
