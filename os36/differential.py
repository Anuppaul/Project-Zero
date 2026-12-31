"""Execute the exact control page natively and check full spans and canaries.
Linux x86-64 host only. MAP_FIXED_NOREPLACE refuses occupied virtual addresses.
"""
from lab36 import *
from records import *
from oracle36 import text_image,mixed
import ctypes as c,statistics
lib=c.CDLL(None)
lib.mmap.restype=c.c_void_p
def put(at,data,prot):
    assert lib.mmap(c.c_void_p(at),len(data),3,0x100022,-1,0)==at
    c.memmove(at,data,len(data))
    assert lib.mprotect(c.c_void_p(at),len(data),prot)==0
put(SDK,z.controls.body(f.k.Bytes).ljust(4096,b'\xcc')+CODE,5)
put(SDK+0x40000,RO,1)
call=c.CFUNCTYPE(c.c_long,c.c_void_p,c.c_long,c.c_void_p,c.c_long,c.c_void_p,c.c_long)(ADDR[135])
for s,expected in [('',[0]),('বাংলা',[0,9,15]),('ক্ষ',[0,9]),('aকর্ম',[0,1,4,13]),('x'*84,list(range(85)))]:
    out=c.create_string_buffer(680);src=s.encode()
    n=call(src,len(src),ADDR[133],15656,out,85)
    assert n==len(expected) and list(struct.unpack('<170I',out.raw)[0:2*n:2])==expected
put(WORK,bytes(0xb0000),3)
put(VA,bytes(0x150000),3)
from scene36 import VIEW,PIX
shim=bytes.fromhex('53 4155 4156 4157 4883ec08 49bf'+q(VIEW)+'49be'+q(PIX)+'49bd'+q(VIEW+512)+'31db 48b8'+q(SDK)+'ffd0 4883c408 415f 415e 415d 5b c3')
put(VA+0x180000,shim,5)
paint=c.CFUNCTYPE(None)(VA+0x180000)
c.memmove(VIEW+512,struct.pack('<8I',1,0,0,0,414,400,0,2),32)
times=[];pixels=0
for s in ['','AV','English','বাংলা','কর্ম','Project Zero','a\nb\nc','ক্ষ','abc 123','বাংলা লেখা','কলকাতা',
          'A বাংলা B','১ ২ ৩','আমার','ক্','নতুন','দৌড়','বাড়ি','সূর্য','A-B C','a'*84,'\n'*84,'া','া hello']:
    data=s.encode()
    for w,h in [(272,104),(400,120),(180,52)]:
        for cur,anchor in [(0,0),(len(data),0),(len(data),len(data))]:
            shown=s.replace('া','?',1) if s.startswith('া') else s
            adjust=len(data)-len(shown.encode())
            img=text_image(shown,max(cur-adjust,0),max(anchor-adjust,0),w,h,0x66ffd1)
            raw=img.tobytes('raw','BGRX')
            raw=bytearray(raw);raw[3::4]=bytes(w*h)
            c.memmove(VIEW2+2048,struct.pack('<10I88s',0,0,w,h,0x66ffd1,7,0,len(data),cur,anchor,data),128)
            l,t0,r,bottom=(5,32,w,28+h) if anchor else (4,28,4+w,28+h)
            c.memmove(VIEW,struct.pack('<8I',2,1,0,0,l,t0,r,bottom),32)
            guard=bytearray(b'~'*1228800)
            c.memset(PIX,126,len(guard))
            start=time.perf_counter_ns();paint();times.append(time.perf_counter_ns()-start)
            for y in range(t0,bottom):
                src=4*((y-28)*w+l-4);dst=4*(640*y+l)
                guard[dst:dst+4*(r-l)]=raw[src:src+4*(r-l)]
            assert c.string_at(PIX,len(guard))==guard,(s,w,h,cur,anchor,c.string_at(CANVAS,4))
            pixels+=(r-l)*(bottom-t0)
print('HarfBuzz',mixed.b.version,'native renders',len(times),'visible pixels',pixels,'median ns',statistics.median(times))
print('PASS grapheme boundaries, 84-byte capacity, fallback, clipping, selection and viewport scroll')
