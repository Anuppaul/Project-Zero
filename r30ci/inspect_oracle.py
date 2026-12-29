"""Independent strict profile and explicit relocation-evidence oracle."""
import struct
MAX=1048576
NO=0xffffffff
MAGIC=b'PZINSP01'
def wrap(image,records):
 return b'PZINS01\0'+struct.pack('<II',len(image),len(records))+image+b''.join(struct.pack('<4I',*r) for r in records)
def report(status=0,profile=0,size=0,entry=0,count=0,index=NO,segments=()):
 return struct.pack('<8s18I',MAGIC,status,profile,size,entry,count,index,*[x for s in segments for x in s],*[0]*(12-4*len(segments)))
def inspect(raw):
 def fail(code,index=NO):return code,report(status=code,index=index)
 if len(raw)<8 or len(raw)>=0x102001:return fail(2)
 count=0;side=b''
 if raw[:4]==b'PZIN':
  if raw[:8]!=b'PZINS01\0' or len(raw)<16:return fail(2)
  sz,count=struct.unpack_from('<II',raw,8)
  if sz>MAX or not 1<=count<=256 or len(raw)!=16+sz+16*count:return fail(2)
  b=raw[16:16+sz];side=raw[16+sz:]
 else:
  b=raw
  if len(b)>MAX:return fail(2)
 if len(b)<64:return fail(4)
 ident,typ,machine,version,entry,phoff,shoff,flags,ehsize,phsize,n,shsize,shnum,shstr=struct.unpack_from('<16sHHIQQQIHHHHHH',b)
 if (ident,typ,machine,version,phoff,shoff,flags,ehsize,phsize,shsize,shnum,shstr)!=(b'\x7fELF\x02\x01\x01'+bytes(9),2,62,1,64,0,0,64,56,0,0,0) or n not in (2,4):return fail(4)
 header=64+n*56
 if len(b)<header or struct.unpack_from('<IIQQQQQQ',b,header-56)!=(0x6474e551,6,0,0,0,0,0,16):return fail(4)
 segments=[];prev=0
 for i in range(n-1):
  p=struct.unpack_from('<IIQQQQQQ',b,64+i*56);typ,flags,off,va,pa,fs,ms,align=p
  if p==(0,)*8 and i:segments.append((0,0,0,0));continue
  expected=(prev+4095)&-4096
  if (typ,flags,off,va,pa,align)!=(1,(5,4,6)[i],expected,0x400000+expected,0x400000+expected,4096) or not 0<ms<=MAX or fs>ms or (i!=2 and fs!=ms) or off+ms>MAX or off+fs>len(b) or (i==0 and fs<=header) or any(b[prev:off]):return fail(5,i)
  segments.append((off,fs,ms,flags));prev=off+fs
 if prev!=len(b):return fail(5,n-2)
 if not header<=entry-0x400000<segments[0][1]:return fail(6)
 end=0
 for i in range(count):
  src,dst,k,res=struct.unpack_from('<4I',side,16*i);w=4 if k==1 else 8
  if k not in (1,2) or res or src<end or src<header or dst<header or src+w>MAX or dst>=MAX:return fail(7,i)
  if not any(ms and off<=src and src+w<=off+fs for off,fs,ms,flags in segments) or not any(ms and off<=dst<off+ms for off,fs,ms,flags in segments):return fail(7,i)
  if b[src:src+w]!=struct.pack('<i' if k==1 else '<Q',dst-src-4 if k==1 else 0x400000+dst):return fail(7,i)
  end=src+w
 return 0,report(0,1 if n==2 else 2,len(b),entry-0x400000,count,segments=segments)
