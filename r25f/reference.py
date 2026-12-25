"""Independent exact bytes and hashlib oracle; no runtime dependency."""
import struct,hashlib
from dictionary import FORMS
BY_FIRST={}
for id,(p,m,s) in enumerate(FORMS,16):BY_FIRST.setdefault(p[0],[]).append((id,(p,m,s)))
MAX=1048576;WIRE=4*MAX+48;MAGIC=b'PZIRP01\0'
def header(raw):return MAGIC+struct.pack('<II',len(raw),0)+hashlib.sha256(raw).digest()
def encode(raw):
 if len(raw)>MAX:raise ValueError
 out=bytearray(header(raw));i=0;literal=bytearray()
 def flush():
  if literal:out.extend(b'\0'+struct.pack('<H',len(literal))+literal);literal.clear()
 while i<len(raw):
  if raw[i:i+4]==bytes(4):
   end=i+4;bound=min(i+65535,len(raw))
   while end<bound and raw[end]==0:end+=1
   flush();out.extend(b'\1'+struct.pack('<H',end-i));i=end;continue
  for id,(p,m,s) in BY_FIRST.get(raw[i],()):
   end=i+len(p)+m+len(s)
   if end<=len(raw) and raw.startswith(p,i) and raw.startswith(s,i+len(p)+m):
    flush();out.append(id);out.extend(raw[i+len(p):i+len(p)+m]);i=end;break
  else:
   literal.append(raw[i]);i+=1
   if len(literal)==65535:flush()
 flush();return bytes(out)
def decode(wire):
 if not 48<=len(wire)<=WIRE or wire[:8]!=MAGIC:return 2,b''
 size,res=struct.unpack_from('<II',wire,8)
 if size>MAX or res:return 2,b''
 pos=48;out=bytearray()
 while pos<len(wire):
  id=wire[pos];pos+=1
  if id<=1:
   if pos+2>len(wire):return 2,b''
   n=struct.unpack_from('<H',wire,pos)[0];pos+=2
   if not n or n>size-len(out):return 2,b''
   if id==0:
    if pos+n>len(wire):return 2,b''
    out.extend(wire[pos:pos+n]);pos+=n
   else:out.extend(bytes(n))
  elif 16<=id<16+len(FORMS):
   p,m,s=FORMS[id-16];n=len(p)+m+len(s)
   if pos+m>len(wire) or n>size-len(out):return 2,b''
   out.extend(p);out.extend(wire[pos:pos+m]);out.extend(s);pos+=m
  else:return 2,b''
 if len(out)!=size:return 2,b''
 if hashlib.sha256(out).digest()!=wire[16:48]:return 4,b''
 return 0,bytes(out)
