"""External package placement. Native decoding and RX page ownership in Zero OS."""
from layout44l import *
import registry_abi as abi
import frames
from contextlib import contextmanager
from unittest.mock import patch
from functools import lru_cache

MAGIC=b'\x0f\x0bPZXL01'
LIMIT=23*4096
SPLIT=16*4096
ENTRY=abi.VA+0x16000

@lru_cache(maxsize=4)
def packet(raw):
    # Literal spans and overlapping backward copies. All offsets are within
    # this signed extent. No dictionary or host data accompanies the package.
    if not SPLIT<len(raw)<=LIMIT:raise ValueError('extent size')
    out=bytearray(MAGIC+struct.pack('<I',len(raw)))
    recent={}
    i=start=0
    def flush(end):
        nonlocal start
        while end>start:
            n=min(128,end-start)
            out.append(n-1)
            out.extend(raw[start:start+n])
            start+=n
    while i<len(raw):
        key=raw[i:i+4]
        pos=recent.get(key,-65536)
        recent[key]=i
        if i-pos<=65535:
            n=4
            while n<130 and i+n<len(raw) and raw[i+n]==raw[pos+n]:n+=1
            flush(i)
            out.extend(struct.pack('<BH',n+125,i-pos))
            for k in range(i+1,i+n):recent[raw[k:k+4]]=k
            i+=n
            start=i
        else:i+=1
    flush(i)
    if len(out)>SPLIT:raise ValueError('signed record capacity')
    return bytes(out)

def unpack(pkg):
    size=struct.unpack_from('<I',pkg,20)[0]
    stream=pkg[256:256+size]
    assert 12<size<=SPLIT and stream[:8]==MAGIC
    goal=struct.unpack_from('<I',stream,8)[0]
    assert SPLIT<goal<=LIMIT
    out=bytearray()
    i=12
    while i<size:
        op=stream[i]
        i+=1
        if op<128:
            out.extend(stream[i:i+op+1])
            i+=op+1
        else:
            distance=struct.unpack_from('<H',stream,i)[0]
            i+=2
            assert 0<distance<=len(out)
            for _ in range(op-125):out.append(out[-distance])
        assert len(out)<=goal
    assert i==size and len(out)==goal
    return bytes(out)

def decoder(a):
    # RDI, EDX output base and exact bytes. RSI, ECX input base and length.
    # R8 input end, R9 output end, R10 output start. Fail before any overrun.
    h,L,j=a.h,a.l,a.r
    def br(cc,n='xl_bad'):j('0f'+cc,n)
    L('xl_decode')
    h('fc 4c8d040e 4c8d0c17 4989fa')
    L('xl_token');h('4c39c6');br('84','xl_end');br('87')
    h('0fb60e 48ffc6 80f980');br('83','xl_match')
    h('ffc1 488d040e 4c39c0');br('87')
    h('488d040f 4c39c8');br('87')
    h('f3a4');j('e9','xl_token')
    L('xl_match')
    h('488d4602 4c39c0');br('87')
    h('0fb716 4883c602 85d2');br('84')
    h('4889f8 4c29d0 4839d0');br('82')
    h('83e97d 488d040f 4c39c8');br('87')
    h('56 4889fe 4829d6 f3a4 5e');j('e9','xl_token')
    L('xl_end');h('4c39cf');br('85')
    h('31c0 c3')
    L('xl_bad');h('6aff58 c3')

class Extent:
    def __init__(self,a):self.a=a
    def __getattr__(self,k):return getattr(self.a,k)
    def h(self,s):
        h,j,L=self.a.h,self.a.r,self.a.l
        w=abi.WORK
        if s=='418baf'+d(w+20)+'81c5ff0f0000 c1ed0c 83c508 31db':
            # Authenticated package only. Keep the old frame path for v1-11
            # and all other applications, including the desktop.
            h('31db 418baf'+d(w+20)+'4181bf'+d(w+12)+d(base.IDENT));j('0f85','xl_count')
            h('4183bf'+d(w+24)+'0c');j('0f82','xl_count')
            h('4183bf'+d(w+32)+'00');j('0f85','build_fail')
            h('83fd0c');j('0f86','build_fail')
            h('48b8'+MAGIC.hex()+'493987'+d(w+256));j('0f85','build_fail')
            h('418baf'+d(w+264)+'81fd'+d(SPLIT));j('0f86','build_fail')
            h('81fd'+d(LIMIT));j('0f87','build_fail')
            L('xl_count');h('81c5ff0f0000 c1ed0c 83c508 31db')
        elif s=='4889d7 498db7'+d(w+256)+'418b8f'+d(w+20)+'f3a4':
            h(s[:-4]+'83fd18');j('0f86','xl_old')
            h('4883c60c 83e90c 418b97'+d(w+264));j('e8','xl_decode')
            h('85c0');j('0f85','build_abort')
            j('e9','xl_copied')
            L('xl_old');h('f3a4')
            L('xl_copied')
        elif s=='418b04de 2500f0ffff 4883c805 498984dde02f0000':
            # The first 16 text pages remain at +0x4000. Leave the signed
            # RO and private RW pages in place. Resume RX at +0x16000.
            h('418b04de 2500f0ffff 4883c805 83fb18');j('0f82','xl_first')
            h('498984ddf02f0000');j('e9','build_next')
            L('xl_first');h('498984dde02f0000')
        elif s=='bb18000000 83c518':
            # The extension borrows the optional heap frames. Never let a
            # resize release executable pages owned by this mapping.
            h('4983bdb030000000');j('0f84','xl_heap')
            h('48c7c0eaffffff');j('e9','heap_done')
            L('xl_heap');h(s)
        else:h(s)

@contextmanager
def expanded():
    original=frames.emit
    def build(a,*args,**kwargs):
        original(Extent(a),*args,**kwargs)
        decoder(a)
    with patch.object(frames,'emit',build):
        yield
