"""Independent hashlib oracle; explicit byte operations, not runtime."""
import hashlib,struct
MAX=1048576
MAGIC=b'PZPAT01\0'
def apply(original,edits):
 prev=-1;end=0;out=[]
 for off,old,new in edits:
  if not (prev<off<=len(original) and off>=end and 0<=old<=len(original)-off and (old or new)):raise ValueError('edit')
  out.append(original[end:off]);out.append(new);end=off+old;prev=off
 out.append(original[end:]);return b''.join(out)
def wire(original,edits,expected=None):
 if expected is None:expected=apply(original,edits)
 return MAGIC+struct.pack('<4I',len(original),len(expected),len(edits),0)+hashlib.sha256(original).digest()+hashlib.sha256(expected).digest()+b''.join(struct.pack('<4I',off,old,len(new),0) for off,old,new in edits)+original+b''.join(new for off,old,new in edits)
def patch(raw):
 if len(raw)<88 or len(raw)>=0x202001 or raw[:8]!=MAGIC:return 2,b''
 bs,ns,n,res=struct.unpack_from('<4I',raw,8)
 if not (1<=bs<=MAX and 1<=ns<=MAX and 1<=n<=256 and not res):return 2,b''
 pos=88+16*n
 if pos+bs>len(raw):return 2,b''
 old=raw[pos:pos+bs];pos+=bs
 if hashlib.sha256(old).digest()!=raw[24:56]:return 4,b''
 prev=-1;end=0;out=bytearray()
 for i in range(n):
  off,ol,nl,res=struct.unpack_from('<4I',raw,88+16*i)
  if res or not (prev<off<=bs and off>=end and ol<=bs-off and (ol or nl) and nl<=ns):return 2,b''
  if len(out)+off-end+nl>ns or pos+nl>len(raw):return 2,b''
  out.extend(old[end:off]);out.extend(raw[pos:pos+nl]);pos+=nl;end=off+ol;prev=off
 if pos!=len(raw) or len(out)+bs-end!=ns:return 2,b''
 out.extend(old[end:])
 if hashlib.sha256(out).digest()!=raw[56:88]:return 5,b''
 return 0,bytes(out)
def delta(a,b):
 # Explicit offline evidence, no native patch inference. Compact one span for length changes.
 if len(a)!=len(b):
  i=0
  while i<min(len(a),len(b)) and a[i]==b[i]:i+=1
  j=0
  while j<min(len(a),len(b))-i and a[-1-j]==b[-1-j]:j+=1
  return [(i,len(a)-i-j,b[i:len(b)-j])]
 edits=[];i=0
 while i<len(a):
  if a[i]==b[i]:i+=1;continue
  start=i
  while i<len(a) and a[i]!=b[i]:i+=1
  edits.append((start,i-start,b[start:i]))
 return edits
