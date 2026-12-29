"""Independent catalog/selection/wire oracle; external testing only."""
import hashlib,struct
import link_oracle as lr
import inspect_oracle as ir
MAX=1048576;CATMAX=8388608;CAP=0x904000
def sha(b):return hashlib.sha256(b).digest()
def build(pin,raw):
 if len(pin)!=64 or any(c not in '0123456789abcdef' for c in pin):return 1,b''
 if not 40<=len(raw)<CAP or raw[:8]!=b'PZSDK01\0':return 2,b''
 target,cl,n,r,ei,eo,ls,res=struct.unpack_from('<8I',raw,8)
 pos=40+cl+56*n+24*r
 if target!=1 or res or not 24<=cl<=CATMAX or not 1<=n<=32 or r>256 or ls>MAX or pos+ls!=len(raw):return 2,b''
 cat=raw[40:40+cl]
 if sha(cat).hex()!=pin:return 4,b''
 if cat[:8]!=b'PZCAT01\0':return 5,b''
 target,cn,ps,res=struct.unpack_from('<4I',cat,8)
 cursor=24+56*cn
 if target!=1 or res or not 1<=cn<=1024 or not 1<=ps<=CATMAX or cursor+ps!=len(cat):return 5,b''
 table={};prev=0
 for i in range(cn):
  off=24+56*i;id,v,fs,a,k,res=struct.unpack_from('<6I',cat,off)
  if not (id>prev and v and 1<=fs<=MAX and 1<=a<=4096 and not a&(a-1) and k<=1 and not res and cursor+fs<=len(cat)):return 5,b''
  b=cat[cursor:cursor+fs];d=cat[off+24:off+56]
  if sha(b)!=d:return 5,b''
  table[id]=(v,b,a,k,d);cursor+=fs;prev=id
 if cursor!=len(cat):return 5,b''
 cs=[];size=0
 for i in range(n):
  off=40+cl+56*i;id,v,fs,ms,a,k=struct.unpack_from('<6I',raw,off);d=raw[off+24:off+56]
  if id:
   if id not in table:return 6,b''
   ver,b,aa,kk,hh=table[id]
   if (v,fs,ms,a,k,d)!=(ver,len(b),len(b),aa,kk,hh):return 6,b''
  else:
   if v:return 6,b''
   if fs>MAX or pos+fs>len(raw):return 2,b''
   b=raw[pos:pos+fs];pos+=fs
   if sha(b)!=d:return 7,b''
  size+=fs
  if size>MAX:return 2,b''
  cs.append((b,ms,a,k))
 if pos!=len(raw):return 2,b''
 rs=[struct.unpack_from('<6I',raw,40+cl+56*n+24*i) for i in range(r)]
 try:out=lr.link(lr.wire(cs,rs,(ei,eo)))
 except (ValueError,struct.error,IndexError):return 8,b''
 if ir.inspect(out)[0]:return 9,b''
 return 0,out
