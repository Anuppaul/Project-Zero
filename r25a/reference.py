"""Independent explicit layout reference; not delivered native runtime."""
import struct
MAX=1048576
MAGIC=b'PZLAY01\0'
def wire(components,relocs=(),entry=(0,0)):
 return MAGIC+struct.pack('<6I',len(components),len(relocs),*entry,sum(len(b) for b,a in components),0)+b''.join(struct.pack('<II',len(b),a) for b,a in components)+b''.join(struct.pack('<6I',*r) for r in relocs)+b''.join(b for b,a in components)
def link(raw):
 def ck(c):
  if not c:raise ValueError('invalid PZLAY01')
 ck(32<=len(raw)<=0x102000 and raw[:8]==MAGIC)
 n,r,ei,eo,ps,res=struct.unpack_from('<6I',raw,8)
 ck(1<=n<=32 and r<=256 and 1<=ps<=MAX and not res)
 pos=32+8*n+24*r;ck(pos+ps==len(raw))
 image=bytearray(176);meta=[]
 for i in range(n):
  size,align=struct.unpack_from('<II',raw,32+i*8)
  ck(1<=size<=MAX and 1<=align<=4096 and not align&(align-1))
  start=(len(image)+align-1)&-align;ck(start+size<=MAX and pos+size<=len(raw))
  image.extend(bytes(start-len(image)));image.extend(raw[pos:pos+size]);meta.append((start,size));pos+=size
 ck(pos==len(raw) and ei<n and eo<meta[ei][1])
 end=0
 for i in range(r):
  si,so,ti,to,kind,res=struct.unpack_from('<6I',raw,32+n*8+i*24)
  ck(si<n and ti<n and kind in (1,2) and not res)
  w=4 if kind==1 else 8
  ss,sl=meta[si];ts,tl=meta[ti];ck(so+w<=sl and to<tl)
  src=ss+so;dst=ts+to;ck(src>=end and image[src:src+w]==bytes(w));end=src+w
  struct.pack_into('<i' if kind==1 else '<Q',image,src,dst-src-4 if kind==1 else 0x400000+dst)
 size=len(image);entry=0x400000+meta[ei][0]+eo
 struct.pack_into('<16sHHIQQQIHHHHHH',image,0,b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,entry,64,0,0,64,56,2,0,0,0)
 struct.pack_into('<IIQQQQQQ',image,64,1,5,0,0x400000,0x400000,size,size,4096)
 struct.pack_into('<IIQQQQQQ',image,120,0x6474e551,6,0,0,0,0,0,16)
 return bytes(image)
