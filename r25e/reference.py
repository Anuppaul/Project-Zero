"""Independent workflow oracle; external testing only."""
import importlib.util,hashlib,struct
from catalog import R,CAT
def mod(name,path):
 spec=importlib.util.spec_from_file_location(name,R.parent/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
link=mod('linkref','r25b/reference.py');patch=mod('patchref','r25d/reference.py');inspect=mod('inspectref','r25c/reference.py')
def decode(b):
 lines=b.split(b'\n')
 if len(lines)<4 or lines[0]!=b'PZ-BGF/1 linux-x86_64-elf' or lines[-1] or len(lines)-3>8192:raise ValueError
 def number(s):
  if not s or len(s)>7 or s[:1]==b'0' or not s.isdigit():raise ValueError
  return int(s)
 n=number(lines[1]);o=bytearray()
 if not 64<=n<=1048576:raise ValueError
 for line in lines[2:-1]:
  if line[:1]==b'h':
   v=line[1:]
   if not v or len(v)%2 or any(c not in b'0123456789abcdef' for c in v):raise ValueError
   o.extend(bytes.fromhex(v.decode()))
  elif line[:1]==b'z':
   k=number(line[1:])
   if k>n-len(o):raise ValueError
   o.extend(bytes(k))
  elif line[:1]==b'c':
   d,k=map(number,line[1:].split(b','))
   if d>len(o) or k>n-len(o):raise ValueError
   for _ in range(k):o.append(o[-d])
  else:raise ValueError
  if len(o)>n:raise ValueError
 if len(o)!=n:raise ValueError
 return bytes(o)
def flow(raw):
 if not 32<=len(raw)<0x700000 or raw[:8]!=b'PZFLOW1\0':return 2,b''
 n,r,ei,eo,pl,rl=struct.unpack_from('<6I',raw,8)
 pos=32+56*n+24*r
 if not (1<=n<=32 and r<=256 and 88<=pl<=2101336 and 1<=rl<=3*1048576 and pos<=len(raw)):return 2,b''
 cs=[];length=0
 for i in range(n):
  off=32+56*i
  id,v,fs,ms,a,k=struct.unpack_from('<6I',raw,off)
  if id==0:
   if v or pos+fs>len(raw):return 2,b''
   b=raw[pos:pos+fs];pos+=fs
  elif id in CAT and v==1 and fs==ms==len(CAT[id]) and k==0:b=CAT[id]
  else:return 2,b''
  length+=fs
  if length>1048576:return 2,b''
  if hashlib.sha256(b).digest()!=raw[off+24:off+56]:return 4,b''
  cs.append((b,ms,a,k))
 if pos+pl+rl!=len(raw):return 2,b''
 rs=[struct.unpack_from('<6I',raw,32+56*n+24*i) for i in range(r)]
 try:old=link.link(link.wire(cs,rs,(ei,eo)))
 except (ValueError,struct.error,IndexError):return 5,b''
 if inspect.inspect(old)[0]:return 6,b''
 req=raw[pos:pos+pl];code,new=patch.patch(req)
 if code:return 7,b''
 count=struct.unpack_from('<I',req,16)[0];size=struct.unpack_from('<I',req,8)[0];start=88+16*count
 if req[start:start+size]!=old:return 7,b''
 if inspect.inspect(new)[0]:return 6,b''
 try:recv=decode(raw[pos+pl:])
 except (ValueError,TypeError):return 8,b''
 if recv!=new:return 8,b''
 return 0,new
