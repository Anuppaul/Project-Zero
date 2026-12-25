"""Independent PZLAY02 oracle."""
import struct
MAX=1048576
MAGIC=b'PZLAY02\0'
def wire(cs,rs=(),entry=(0,0)):
 return MAGIC+struct.pack('<6I',len(cs),len(rs),*entry,sum(len(b) for b,m,a,k in cs),0)+b''.join(struct.pack('<4I',len(b),m,a,k) for b,m,a,k in cs)+b''.join(struct.pack('<6I',*r) for r in rs)+b''.join(b for b,m,a,k in cs)
def link(raw):
 def ck(v):
  if not v:raise ValueError('invalid PZLAY02')
 ck(32<=len(raw)<=0x102000 and raw[:8]==MAGIC)
 n,r,ei,eo,ps,res=struct.unpack_from('<6I',raw,8)
 ck(1<=n<=32 and r<=256 and 1<=ps<=MAX and not res)
 pos=32+16*n+24*r;ck(pos+ps==len(raw))
 image=bytearray(288);meta=[];segments={};kind=0;start=0;memend=288
 for i in range(n):
  fs,ms,align,k=struct.unpack_from('<4I',raw,32+16*i)
  ck(0<=k<=2 and (i!=0 or k==0) and k>=kind)
  ck(0<ms<=MAX and fs<=ms and 1<=align<=4096 and not align&(align-1))
  ck(fs==ms or (k==2 and i==n-1))
  if k!=kind:
   segments[kind]=(start,len(image)-start,memend-start)
   start=(len(image)+4095)&-4096;image.extend(bytes(start-len(image)));kind=k
  off=(len(image)+align-1)&-align;memend=off+ms
  ck(memend<=MAX and pos+fs<=len(raw))
  image.extend(bytes(off-len(image)));image.extend(raw[pos:pos+fs]);meta.append((off,fs,ms,k));pos+=fs
 segments[kind]=(start,len(image)-start,memend-start)
 ck(pos==len(raw) and ei<n and meta[ei][3]==0 and eo<meta[ei][1])
 end=0
 for i in range(r):
  si,so,ti,to,k,res=struct.unpack_from('<6I',raw,32+16*n+24*i)
  ck(si<n and ti<n and k in (1,2) and not res)
  w=4 if k==1 else 8;ss,sf,_,_=meta[si];ts,_,tm,_=meta[ti];ck(so+w<=sf and to<tm)
  src=ss+so;dst=ts+to;ck(src>=end and image[src:src+w]==bytes(w));end=src+w
  struct.pack_into('<i' if k==1 else '<Q',image,src,dst-src-4 if k==1 else 0x400000+dst)
 struct.pack_into('<16sHHIQQQIHHHHHH',image,0,b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x400000+meta[ei][0]+eo,64,0,0,64,56,4,0,0,0)
 for k,(off,fs,ms) in segments.items():struct.pack_into('<IIQQQQQQ',image,64+56*k,1,(5,4,6)[k],off,0x400000+off,0x400000+off,fs,ms,4096)
 struct.pack_into('<IIQQQQQQ',image,232,0x6474e551,6,0,0,0,0,0,16)
 return bytes(image)
