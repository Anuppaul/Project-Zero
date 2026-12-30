#!/usr/bin/env python3
"""Independent offline tests for historical catalog IDs 1–132 (38 Q/R records).
Usage: python3 -B test_historical_early.py PATH_TO_R30R_CATALOG [RESULT_JSON]
All calls are to exact trusted catalog machine bytes, RW->RX sealed; R entries
are data only. Python is solely the external test harness and oracle.
"""
import ctypes as C
import hashlib, json, mmap, os, random, socket, struct, tempfile, time, sys, bisect, fcntl, select, collections
from pathlib import Path
if len(sys.argv) not in (2,3) or not __debug__:
    raise SystemExit('usage: test_historical_early.py CATALOG [RESULT_JSON]; assertions required')
raw=Path(sys.argv[1]).read_bytes(); SHA='91206a80e095ed5470e00e6614a7751cf58aa7bb8b9d2d546f16aae1ae199898'
assert hashlib.sha256(raw).hexdigest()==SHA
magic,v,count,total,res=struct.unpack_from('<8s4I',raw); off=24+count*56
assert (magic,v,count,total,res)==(b'PZCAT01\0',1,170,len(raw)-off,0)
rows={}
for i in range(count):
    k,v,n,align,mode,res,d=struct.unpack_from('<6I32s',raw,24+56*i); b=raw[off:off+n];off+=n
    assert k not in rows and n and len(b)==n and hashlib.sha256(b).digest()==d and v==1 and not res and mode in (0,1) and align and not align&(align-1)
    rows[k]=(b,mode,d.hex())
assert off==len(raw)
wanted={1,2,3,4,5,*range(100,133)}
assert {k for k in rows if k<=132}==wanted
P,Q,U,I,S=C.c_void_p,C.c_uint64,C.c_uint32,C.c_int32,C.c_int64
lib=C.CDLL(None,use_errno=True);lib.mprotect.argtypes=[P,C.c_size_t,C.c_int];lib.mprotect.restype=C.c_int
lib.mincore.argtypes=[P,C.c_size_t,P];lib.mincore.restype=C.c_int
calls=collections.Counter(); checks=collections.Counter();keep=[];rng=random.Random(300519)
def buf(b):return C.create_string_buffer(b,max(1,len(b)))
def native(k,ret,*args):
    b,mode,_=rows[k];assert mode==0
    m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m));assert lib.mprotect(p,len(b),5)==0;keep.append(m)
    f=C.CFUNCTYPE(ret,*args)(p)
    def invoke(*a):
        calls[k]+=1
        return f(*a)
    return invoke

def ck(k,condition,context=None):
    assert condition,(k,context)
    checks[k]+=1

def test_hash_resolver():
    sha=native(1,I,P,Q,P);write=native(2,I,P);resolve=native(3,P,P,Q,U,U)
    for n in [0,1,7,55,56,63,64,65,127,128,129,4095,4096,4097,65536,1048575,1048576]+[rng.randrange(2048) for _ in range(97)]:
        data=rng.randbytes(n);src=buf(data);dst=buf(b'X'*34)
        ck(1,sha(src,n,C.byref(dst,1))==0 and dst.raw==b'X'+hashlib.sha256(data).digest()+b'X',n)
    dest=buf(b'X'*32)
    for ptr,n,out in [(None,0,dest),(b'x',1,None),(b'x',1048577,dest)]:ck(1,sha(ptr,n,out)==-1 and dest.raw==b'X'*32)
    # ID2's only external effect is exactly 32 bytes on stdout. Redirect only
    # this test process, restore stdout before any verification diagnostics.
    for n in range(60):
        expected=rng.randbytes(32);r,w=os.pipe();save=os.dup(1)
        try:
            os.dup2(w,1);os.close(w);actual=write(buf(expected));os.dup2(save,1)
            ck(2,actual==0 and os.read(r,64)==expected and os.read(r,1)==b'')
        finally:
            os.dup2(save,1);os.close(save);os.close(r)
    # Failure using local kernel /dev/full; no external resource or writes.
    save=os.dup(1);fd=os.open('/dev/full',os.O_WRONLY)
    try:os.dup2(fd,1);result=write(buf(bytes(32)))
    finally:os.dup2(save,1);os.close(save);os.close(fd)
    ck(2,result==1)
    # Verify actual historical images as R data, and address-only resolver results.
    data4,data5=rows[4][0],rows[5][0]
    for k,expect in [(4,'a6c3d2b09f394f52b06ba9b422c570506c627a3c4a6f06b2e84a8fb6da85d290'),(5,'f05bb7c70dd09cab494415b4d87d36ff6ea9ff3ed3e68e3370de33ef5a862cd6')]:
        b,mode,d=rows[k];ck(k,mode==1 and len(b)==6335 and d==expect and b[:8]==b'PZNETSDK')
        ck(k,b[12:16]==struct.pack('<I',k-4))
    ck(4,data4[:12]==data5[:12] and data4[16:]==data5[16:]);ck(5,data4[:12]==data5[:12] and data4[16:]==data5[16:])
    for k in (4,5):
        b=rows[k][0];image=buf(b);p=C.addressof(image)
        for key,offset in enumerate((160,4384,4518,5360,5530),1):ck(3,resolve(image,len(b),key,1)==p+offset)
        # mutate canonical header only in a local mutable test copy; no image code is executed.
        for i in range(160):
            image[i]=bytes([b[i]^0x80])
            ck(3,resolve(image,len(b),1,1) is None,i)
            image[i]=bytes([b[i]])
        for args in [(image,len(b)-1,1,1),(image,len(b),0,1),(image,len(b),6,1),(image,len(b),1,2),(None,len(b),1,1)]:ck(3,resolve(*args) is None)
        ck(k,image.raw==b)

def test_io_resources():
    read=native(100,S,I,P,Q);write=native(101,S,I,P,Q);pread=native(102,S,I,P,Q,S);pwrite=native(103,S,I,P,Q,S);clock=native(104,S);wait=native(105,S,I,U,S)
    for i in range(60):
        payload=rng.randbytes(rng.randrange(1,4097));r,w=os.pipe()
        try:
            ck(101,write(w,buf(payload),len(payload))==len(payload));os.close(w);w=-1
            dst=buf(b'Z'*(len(payload)+2));ck(100,read(r,C.byref(dst,1),len(payload))==len(payload) and dst.raw==b'Z'+payload+b'Z')
            ck(100,read(r,dst,len(payload))==0)
        finally:
            os.close(r)
            if w>=0:os.close(w)
        with tempfile.TemporaryFile() as f:
            fd=f.fileno();orig=rng.randbytes(64);os.write(fd,orig);os.lseek(fd,7,0)
            offset=rng.randrange(64);n=rng.randrange(1,65-offset);dst=buf(b'X'*(n+2));new=rng.randbytes(n)
            ck(102,pread(fd,C.byref(dst,1),n,offset)==n and dst.raw==b'X'+orig[offset:offset+n]+b'X' and os.lseek(fd,0,1)==7)
            ck(103,pwrite(fd,buf(new),n,offset)==n and os.lseek(fd,0,1)==7 and os.pread(fd,64,0)==orig[:offset]+new+orig[offset+n:])
    target=buf(b'_'*32)
    for ident,fn in [(100,read),(101,write)]:
        ck(ident,fn(-1,target,1)==-9);ck(ident,fn(0,target,65537)==-22);ck(ident,fn(0,target,0)==0)
    for ident,fn in [(102,pread),(103,pwrite)]:
        ck(ident,fn(-1,target,1,0)==-9);ck(ident,fn(0,target,1,-1)==-22);ck(ident,fn(0,target,32,2**63-1)==-22);ck(ident,fn(0,target,0,0)==0)
    with tempfile.TemporaryFile() as f:
        fd=f.fileno();fcntl.fcntl(fd,fcntl.F_SETFL,fcntl.fcntl(fd,fcntl.F_GETFL)|os.O_APPEND)
        ck(103,pwrite(fd,b'a',1,0)==-22 and os.fstat(fd).st_size==0)
    old=0
    for _ in range(96):
        a=time.monotonic_ns();t=clock();b=time.monotonic_ns();ck(104,a<=t<=b and t>=old);old=t
    r,w=os.pipe()
    try:
        ck(105,wait(r,1,time.monotonic_ns()-1)==0)
        os.write(w,b'k');ck(105,wait(r,1,time.monotonic_ns()-1)&select.POLLIN)
        ck(105,os.read(r,1)==b'k')
        a=time.monotonic_ns();ck(105,wait(r,1,a+10_000_000)==0 and time.monotonic_ns()-a>=5_000_000)
        ck(105,wait(w,4,time.monotonic_ns()+100_000_000)&select.POLLOUT)
        os.close(w);w=-1;ck(105,wait(r,1,time.monotonic_ns()+100_000_000)&select.POLLHUP)
        ck(105,wait(r,2,time.monotonic_ns()+100_000_000)==-22);ck(105,wait(r,1,time.monotonic_ns()+61_000_000_000)==-22)
    finally:os.close(r);os.close(w) if w>=0 else None
    acquire=native(110,S,P,Q);release=native(111,S,P);dup=native(112,S,P,I);close=native(113,S,P);life=native(114,I,U,U,U)
    for size in [1,4095,4096,4097,16384,1048576]+[rng.randrange(1,8192) for _ in range(30)]:
        rec=(Q*2)(0,0);ck(110,acquire(rec,size)==0 and rec[0]%4096==0 and rec[1]==size)
        addr=rec[0]; ck(110,C.string_at(addr,size)==bytes(size));C.memset(addr,0xA7,size);ck(110,C.string_at(addr,size)==b'\xa7'*size)
        before=list(rec);ck(110,acquire(rec,1)==-16 and list(rec)==before)
        ck(111,release(rec)==0 and list(rec)==[0,0]); ck(111,lib.mincore(addr,1,buf(b'\0'))==-1 and C.get_errno()==12)
        ck(111,release(rec)==0)
    rec=(Q*2)(0,0);ck(110,acquire(rec,0)==-22 and acquire(rec,1048577)==-22 and list(rec)==[0,0]);ck(111,release(None)==-22)
    for i in range(30):
        with tempfile.TemporaryFile() as f:
            fd=f.fileno();os.write(fd,b'abcdef');os.lseek(fd,0,0);slot=I(-1)
            ck(112,dup(C.byref(slot),fd)==0 and slot.value>=3 and slot.value!=fd and fcntl.fcntl(slot.value,fcntl.F_GETFD)&fcntl.FD_CLOEXEC)
            ck(112,os.read(slot.value,3)==b'abc' and os.lseek(fd,0,1)==3)
            ck(112,dup(C.byref(slot),fd)==-16)
            number=slot.value;ck(113,close(C.byref(slot))==0 and slot.value==-1 and os.read(fd,3)==b'def')
            try:os.fstat(number)
            except OSError as exc:ck(113,exc.errno==9)
            else:raise AssertionError('owned fd stayed open')
            ck(113,close(C.byref(slot))==0)
    slot=I(-1);ck(112,dup(C.byref(slot),-1)==-9 and slot.value==-1);ck(113,close(None)==-22)
    for state in range(6):
        for event in range(5):
            for mask in range(6):
                expect=-22
                if state<=3 and event<=2 and mask<=3:
                    if (state,event)==(0,0):expect=-16 if mask else 1
                    elif event==1 and state<=2:expect=2
                    elif event==2 and state>=2:expect=-16 if mask else 3
                ck(114,life(state,event,mask)==expect,(state,event,mask))

def mix(a,b,t,channels=(0,8,16,24)):
    return sum((((a>>sh & 255)*(256-t)+(b>>sh & 255)*t)//256)<<sh for sh in channels)

def test_graphics_socket():
    hit=native(107,I,Q,I,I);rect=native(108,I,P,U,U,Q);toggle=native(109,I,U,U,U)
    for _ in range(350):
        x,y=rng.randrange(-32768,32768),rng.randrange(-32768,32768);w,h=rng.randrange(65536),rng.randrange(65536);packed=int.from_bytes(struct.pack('<hhHH',x,y,w,h),'little')
        for px,py in [(x,y),(x+w,y+h),(x+w-1,y+h-1),(x-1,y),(-2**31,2**31-1)]:ck(107,hit(packed,px,py)==int(x<=px<x+w and y<=py<y+h))
        d,g=rng.getrandbits(32),rng.getrandbits(32);data=buf(b'Z'*22)
        ck(108,rect(C.byref(data,1),d,g,packed)==20 and data.raw==b'Z'+struct.pack('<BBHIIhhHH',70,0,5,d,g,x,y,w,h)+b'Z')
    ck(108,rect(None,1,1,0)==-22)
    for state in range(4):
        for point in range(4):
            for button in [0,1,2,3,255,2**32-1]:
                want=-22 if state>1 or point>1 else (state^1 if point and button==1 else state)
                ck(109,toggle(state,point,button)==want)
    blend=native(115,S,U,U,U);ease=native(116,S,U);scale=native(117,S,U,U,U);roundrect=native(118,S,P,Q,P);line=native(119,S,P,Q,P)
    for t in list(range(257))+[rng.randrange(257) for _ in range(1200)]:
        a,b=rng.getrandbits(32),rng.getrandbits(32);ck(115,blend(a,b,t)==mix(a,b,t))
    ck(115,blend(0,0,257)==-22)
    last=-1
    for t in range(65537):
        n=ease(t);ck(116,n==t*t*(196608-2*t)//2**32 and n>=last);last=n
    ck(116,ease(65537)==-22)
    for _ in range(1200):
        w=rng.getrandbits(32);m=rng.randrange(1,2**32);v=rng.randrange(m+1);ck(117,scale(w,v,m)==w*v//m)
    for w,v,m in [(1,1,0),(1,2,1),(0xffffffff,0xffffffff,0xffffffff)]:ck(117,scale(w,v,m)==(-22 if v>m or not m else w*v//m))
    for _ in range(220):
        W,H=rng.randrange(1,23),rng.randrange(1,23);x,y=rng.randrange(W),rng.randrange(H);w,h=rng.randrange(1,W-x+1),rng.randrange(1,H-y+1);radius=rng.randrange(min(w,h)//2+1);a,b=rng.randrange(1<<24),rng.randrange(1<<24);opacity,tex,axis=rng.randrange(257),rng.randrange(33),rng.randrange(3)
        pix=[rng.getrandbits(32) for _ in range(W*H)];out=(U*(len(pix)+2))(0xabcdef01,*pix,0x12345678);d=(U*12)(W,H,x,y,w,h,radius,a,b,opacity,tex,axis)
        for j in range(h):
            for i in range(w):
                dx=max(radius-i,i-(w-1-radius),0);dy=max(radius-j,j-(h-1-radius),0)
                if dx*dx+dy*dy>radius*radius:continue
                num,den=(i,w-1) if axis==0 else (j,h-1)
                color=a if axis==2 or den==0 else mix(a,b,num*256//den)
                if (i^j)&1:color=mix(color,0xffffff,tex)
                k=(y+j)*W+x+i;pix[k]=mix(pix[k]&0xffffff,color,opacity)
        ck(118,roundrect(C.byref(out,4),W*H,d)==0 and list(out)==[0xabcdef01,*pix,0x12345678])
        before=list(out);ck(118,roundrect(C.byref(out,4),W*H-1,d)==-22 and list(out)==before)
    for _ in range(400):
        W,H=rng.randrange(1,24),rng.randrange(1,24);x,y,x1,y1=rng.randrange(W),rng.randrange(H),rng.randrange(W),rng.randrange(H);color=rng.randrange(1<<24);pix=[rng.getrandbits(32) for _ in range(W*H)]
        out=(U*(len(pix)+2))(999,*pix,111);d=(U*7)(W,H,x,y,x1,y1,color);dx=x1-x;dy=y1-y;n=max(abs(dx),abs(dy))
        for j in range(n+1):
            xx=x+(abs(dx*j)//n*(-1 if dx<0 else 1) if n else 0);yy=y+(abs(dy*j)//n*(-1 if dy<0 else 1) if n else 0);pix[yy*W+xx]=color
        ck(119,line(C.byref(out,4),W*H,d)==0 and list(out)==[999,*pix,111])
    ck(119,line(None,1,(U*7)(1,1,0,0,0,0,0))==-22)
    resize=native(120,S,P,Q,P,Q,Q);header=native(121,S,P,U,U,U,U);exact=native(122,S,I,P,Q,U,Q)
    for _ in range(300):
        sw,sh,dw,dh=[rng.randrange(1,25) for _ in range(4)];src=(U*(sw*sh))(*(rng.getrandbits(32) for _ in range(sw*sh)));dst=(U*(dw*dh+2))(0xC0FFEE,*([0]*(dw*dh)),0xF00D);dim=int.from_bytes(struct.pack('<4H',sw,sh,dw,dh),'little')
        oracle=[src[(y*sh//dh)*sw+x*sw//dw] for y in range(dh) for x in range(dw)]
        ck(120,resize(C.byref(dst,4),dw*dh,src,sw*sh,dim)==0 and list(dst)==[0xC0FFEE,*oracle,0xF00D]);before=list(dst)
        ck(120,resize(C.byref(dst,4),dw*dh-1,src,sw*sh,dim)==-22 and list(dst)==before)
    for _ in range(300):
        w=rng.randrange(1,1025);h=rng.randrange(1,16378//w+1);x,y=rng.randrange(-32768,32768),rng.randrange(-32768,32768);d,g=rng.randrange(1,2**32),rng.randrange(1,2**32);out=buf(b'X'*26)
        expect=struct.pack('<BBHIIHHhhBBH',72,2,6+w*h,d,g,w,h,x,y,0,24,0)
        ck(121,header(C.byref(out,1),d,g,w|(h<<16),(x&65535)|((y&65535)<<16))==24+4*w*h and out.raw==b'X'+expect+b'X')
    ck(121,header(None,1,1,0x10001,0)==-22)
    # Authorized local loopback only (no internet or remote services).
    server=socket.socket();server.bind(('127.0.0.1',0));server.listen(1);a=socket.create_connection(server.getsockname());b,_=server.accept();server.close()
    try:
        deadline=lambda:time.monotonic_ns()+1_000_000_000
        for i in range(30):
            src=rng.randbytes(rng.randrange(1,1024));b.sendall(src);out=buf(b'X'*(len(src)+2));ck(122,exact(a.fileno(),C.byref(out,1),len(src),0,deadline())==len(src) and out.raw==b'X'+src+b'X')
            ck(122,exact(a.fileno(),buf(src),len(src),1,deadline())==len(src));got=bytearray()
            b.settimeout(1)
            while len(got)<len(src):got.extend(b.recv(len(src)-len(got)))
            ck(122,got==src)
        a.setblocking(False);flags=fcntl.fcntl(a,fcntl.F_GETFL);out=buf(b'X'*8);b.sendall(b'ab');t=time.monotonic_ns();ck(122,exact(a.fileno(),out,8,0,t+20_000_000)==-110 and out.raw[:2]==b'ab' and time.monotonic_ns()-t>=10_000_000 and fcntl.fcntl(a,fcntl.F_GETFL)==flags)
        ck(122,exact(a.fileno(),out,0,0,deadline())==0);ck(122,exact(a.fileno(),out,8,2,deadline())==-22);ck(122,exact(-1,out,8,0,deadline())==-9)
        b.shutdown(socket.SHUT_WR);ck(122,exact(a.fileno(),out,8,0,deadline())==-32)
    finally:a.close();b.close()

class Insert(C.Structure):_fields_=[('ptr',P),('length',Q)]
class Glyph(C.Structure):_fields_=[('W',U),('H',U),('x',U),('y',U),('w',U),('h',U),('color',U),('opacity',U),('mask',P),('length',Q)]
POOL=['A','é','Ω','Ж','বাংলা','中','😀','\x00','\u0301','\u200d',' ','কি','ক্ষ']
def text(n):return ''.join(rng.choices(POOL,k=rng.randrange(n+1)))
def test_text():
    count=native(106,S,P,Q);dec=native(123,S,P,Q);offset=native(124,S,P,Q,Q);replace=native(125,S,P,Q,Q,Q,Q,P);copy=native(126,S,P,Q,Q,Q,P,Q);glyph=native(127,S,P,Q,P);lookup=native(128,S,P,Q,U);measure=native(129,S,P,Q,U)
    scalars=[0,1,127,128,2047,2048,0xd7ff,0xe000,0xffff,0x10000,0x10ffff]+[rng.randrange(0x110000) for _ in range(1400)]
    for v in scalars:
        b=chr(v).encode('utf-8','surrogatepass');expected=-84 if 0xd800<=v<=0xdfff else 1
        ck(106,count(buf(b),len(b))==expected);ck(123,dec(buf(b+b'\xff'),len(b)+1)==(-84 if expected<0 else (len(b)<<32)|v))
    for _ in range(600):
        s=text(32);b=s.encode();a=rng.randrange(1025);idx=rng.randrange(len(s)+2)
        ck(106,count(buf(b),len(b))==len(s));ck(106,count(buf(b+b'\xff'),len(b)+1)==-84)
        ck(124,offset(buf(b),len(b),idx)==(len(s[:idx].encode()) if idx<=len(s) else -34));ck(124,offset(buf(b+b'\xff'),len(b)+1,idx)==-84)
        ck(129,measure(buf(b),len(b),a)==len(s)*a);ck(129,measure(buf(b+b'\xff'),len(b)+1,a)==-84)
    for b in [b'\x80',b'\xc0\xaf',b'\xf0\x90',b'\xe0\x81\x81',b'\xed\xa0\x80',b'\xf4\x90\x80\x80']:
        ck(106,count(buf(b),len(b))==-84);ck(123,dec(buf(b),len(b))==-84)
    ck(106,count(None,0)==0 and count(None,1)==-22);ck(123,dec(None,0)==0 and dec(None,1)==-22)
    ck(124,offset(None,0,0)==0 and offset(None,0,1)==-34);ck(129,measure(None,0,1025)==-22)
    for _ in range(600):
        s,t=text(16),text(8);raw=s.encode();ins=t.encode();lo,hi=sorted(rng.choices(range(len(s)+1),k=2));expected=(s[:lo]+t+s[hi:]).encode();cap=max(len(raw),len(expected),1)+rng.randrange(5)
        target=buf(b'!'+raw+b'_'*(cap-len(raw))+b'?');src=buf(ins);d=Insert(C.addressof(src),len(ins));n=replace(C.byref(target,1),cap,len(raw),lo,hi,C.byref(d))
        ck(125,n==len(expected) and target.raw[1:1+n]==expected and target.raw[0:1]==b'!' and target.raw[-1:]==b'?')
        expected=s[lo:hi].encode();target=buf(b'X'*(max(len(expected),1)+2));ck(126,copy(buf(raw),len(raw),lo,hi,C.byref(target,1),len(target)-2)==len(expected) and target.raw[1:1+len(expected)]==expected and target.raw[0:1]==b'X' and target.raw[-1:]==b'X')
    target=buf(b'abc');src=buf(b'long');d=Insert(C.addressof(src),4);ck(125,replace(target,3,3,0,0,C.byref(d))==-28 and target.raw==b'abc')
    d=Insert(C.addressof(target)+1,1);ck(125,replace(target,3,3,0,1,C.byref(d))==-22 and target.raw==b'abc')
    ck(126,copy(target,3,0,3,target,2)==-28 and target.raw==b'abc');target=buf(b'abcdef');ck(126,copy(target,6,0,4,C.byref(target,2),4)==4 and target.raw==b'ababcd')
    for _ in range(260):
        W,H=rng.randrange(1,22),rng.randrange(1,22);x,y=rng.randrange(W),rng.randrange(H);w,h=rng.randrange(1,W-x+1),rng.randrange(1,H-y+1);color=rng.randrange(1<<24);opacity=rng.randrange(257);maskbytes=rng.randbytes(w*h);mask=buf(maskbytes);pix=[rng.randrange(1<<24) for _ in range(W*H)];dst=(U*(len(pix)+2))(123,*pix,456)
        d=Glyph(W,H,x,y,w,h,color,opacity,C.addressof(mask),len(maskbytes))
        for j in range(h):
            for i in range(w):
                v=maskbytes[j*w+i];t=((v+(v>>7))*opacity)//256;k=(y+j)*W+x+i;pix[k]=mix(pix[k],color,t,(0,8,16))
        ck(127,glyph(C.byref(dst,4),W*H,C.byref(d))==0 and list(dst)==[123,*pix,456]);before=list(dst);d.opacity=257;ck(127,glyph(C.byref(dst,4),W*H,C.byref(d))==-22 and list(dst)==before)
    for _ in range(600):
        keys=sorted(set(rng.randrange(0xd800) for _ in range(rng.randrange(1,150))));arr=(U*len(keys))(*keys);n=rng.choice(keys) if rng.randrange(2) else rng.randrange(0xd800);i=bisect.bisect_left(keys,n)
        ck(128,lookup(arr,len(keys),n)==(i if i<len(keys) and keys[i]==n else -2))
    ck(128,lookup(None,0,0)==-2 and lookup(None,1,0)==-22)
    # Actual fixed-cell asset; structural data integrity and all keys used by
    # native lookup, then real native raster for every mask against the atlas.
    asset,mode,digest=rows[130];n,w,h,adv=struct.unpack_from('<4I',asset,8)
    ck(130,mode==1 and asset[:8]==b'PZFNT001' and (n,w,h,adv)==(316,12,20,12) and len(asset)==24+n*(4+w*h) and digest=='71d27adb8251006f648b3b4b3fdef328e9a9864c9ef3c0f8fbe816cf3413a445')
    keys=struct.unpack_from('<316I',asset,24);ck(130,keys==tuple(sorted(set(keys))) and 0xfffd in keys);arr=(U*n)(*keys)
    for i,k in enumerate(keys):
        ck(128,lookup(arr,n,k)==i);m=asset[24+4*n+i*w*h:24+4*n+(i+1)*w*h];ck(130,len(m)==w*h)
        mask=buf(m);dst=(U*(w*h))();d=Glyph(w,h,0,0,w,h,0xffffff,256,C.addressof(mask),len(m));ck(127,glyph(dst,w*h,C.byref(d))==0 and list(dst)==[mix(0,0xffffff,v+(v>>7),(0,8,16)) for v in m],k)

def encode_state(s,c,a,clip):
    raw=s.encode();cl=clip.encode();return struct.pack('<4I16x1024s1024s',len(raw),c,a,len(cl),raw,cl)
def decode_state(b):
    n,c,a,k=struct.unpack_from('<4I',b);return b[32:32+n].decode(),c,a,b[1056:1056+k].decode()
def editor_model(state,op,shift,insert):
    s,c,a,clip=state;start,end=sorted((c,a))
    if op in (1,2,3,4):
        if op==1:dest=start if c!=a and not shift else max(c-1,0)
        elif op==2:dest=end if c!=a and not shift else min(c+1,len(s))
        elif op==3:dest=0
        else:dest=len(s)
        return s,dest,a if shift else dest,clip
    if op==5:return s,len(s),0,clip
    if op in (9,10):
        if start==end:return state
        clip=s[start:end]
        if op==9:return s,c,a,clip
    if op==7 and start==end:
        if start==0:return state
        start-=1
    if op==8 and start==end:
        if end==len(s):return state
        end+=1
    if op==11:
        if not clip:return state
        insert=clip
    elif op!=6:insert=''
    result=s[:start]+insert+s[end:];dest=start+len(insert)
    return None if len(result.encode())>1024 else (result,dest,dest,clip)

def test_editor():
    edit=native(131,S,P,Q,U,U,P,Q);key=native(132,Q,U,U)
    for _ in range(120):
        s=text(24);state=(s,rng.randrange(len(s)+1),rng.randrange(len(s)+1),text(10));b=buf(b'!'+encode_state(*state)+b'?')
        for _ in range(90):
            op=rng.randrange(1,12);shift=rng.randrange(2) if op<=4 else 0;ins=text(9) if op==6 else '';raw=ins.encode();before=b.raw;expected=editor_model(state,op,shift,ins)
            result=edit(C.byref(b,1),2080,op,shift,buf(raw) if raw else None,len(raw))
            ck(131,(result==-28 and b.raw==before) if expected is None else (result==0 and decode_state(b.raw[1:-1])==expected and b.raw[0:1]==b'!' and b.raw[-1:]==b'?'),(op,state,expected,result))
            if expected is not None:state=expected
    for bad,op,sh,src,n,size,expect in [(encode_state('abc',4,0,''),1,0,None,0,2080,-34),(encode_state('abc',0,0,''),1,2,None,0,2080,-22),(encode_state('abc',0,0,''),0,0,None,0,2080,-22),(encode_state('abc',0,0,''),1,0,None,0,2079,-22),(encode_state('abc',0,0,''),6,0,buf(b'\xff'),1,2080,-84),(encode_state('a'*1024,0,0,''),6,0,buf(b'b'),1,2080,-28)]:
        b=buf(bad);ck(131,edit(b,size,op,sh,src,n)==expect and b.raw==bad)
    nav={0xff51:1,0xff53:2,0xff50:3,0xff57:4};control={ord('a'):5,ord('c'):9,ord('x'):10,ord('v'):11};delkeys={0xff08:7,0xffff:8}
    for sym in [*range(256),*nav,*delkeys,0xff0d,0x1001f600]:
        for flags in range(256):
            expected=0
            if not flags&0xe8:
                if flags&4:expected=control.get(sym|32,0)
                elif sym in nav:expected=nav[sym]|((flags&1)<<8)
                elif sym in delkeys:expected=delkeys[sym]
                elif 32<=sym<=126:expected=(sym<<32)|0x10006
            ck(132,key(sym,flags)==expected,(sym,flags))

start=time.monotonic()
for component_test in (test_hash_resolver,test_io_resources,test_graphics_socket,test_text,test_editor):
    component_test();print('PASS',component_test.__name__,flush=True)
assert set(checks)==wanted and set(calls)==wanted-{4,5,130}
assert all(calls[k]>0 for k in calls)
result={'catalog_sha256':SHA,'record_count':len(wanted),'callable_ids':sorted(calls),'read_only_data_ids':[4,5,130], 'checked_call_count':sum(calls.values()), 'oracle_check_count':sum(checks.values()),'rows':[{'id':k,'native_calls':calls[k],'checks':checks[k],'mode':'R' if rows[k][1] else 'RX','sha256':rows[k][2]} for k in sorted(wanted)],'wall_s':round(time.monotonic()-start,3)}
print(json.dumps(result,indent=2));
if len(sys.argv)==3:Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
