"""Derive explicit evidence from retained developer-authored PZLAY requests (test tooling only)."""
import struct
from pathlib import Path
from reference import wrap
R=Path(__file__).resolve().parent
def evidence(req):
 version=req[6:7];n,r,_,_,_,_=struct.unpack_from('<6I',req,8)
 v2=version==b'2'
 assert req[:8] in (b'PZLAY01\0',b'PZLAY02\0')
 end=288 if v2 else 176;meta=[];kind=0
 for i in range(n):
  if v2:
   fs,ms,a,k=struct.unpack_from('<4I',req,32+16*i)
   if k!=kind:end=(end+4095)&-4096;kind=k
  else:fs,a=struct.unpack_from('<II',req,32+8*i);ms=fs
  off=(end+a-1)&-a;meta.append(off);end=off+fs
 return [(meta[si]+so,meta[ti]+to,k,res) for si,so,ti,to,k,res in (struct.unpack_from('<6I',req,32+n*(16 if v2 else 8)+24*i) for i in range(r))]
def retained():
 for d in ('r25a','r25b'):
  for p in sorted((R.parent/d/'fixtures').glob('*.elf')):
   b=p.read_bytes();req=p.with_suffix('.pzl').read_bytes();rs=evidence(req)
   yield d+'-'+p.stem,b,rs
if __name__=='__main__':
 for name,b,rs in retained():
  if rs:(R/'fixtures'/f'{name}.pzi').write_bytes(wrap(b,rs))
