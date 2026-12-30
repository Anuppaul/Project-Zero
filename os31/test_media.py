"""Independent GPT/FAT32 decoder and exact EFI file recovery."""
import gzip,struct,sys,uuid,zlib,hashlib
from pathlib import Path
def parse(d):
 s=512;n=len(d)//s;assert len(d)%s==0 and n>=100000
 assert d[510:512]==b'\x55\xaa' and d[450]==0xee
 assert struct.unpack_from('<II',d,454)==(1,n-1)
 def header(lba):
  b=d[lba*s:(lba+1)*s];assert b[:8]==b'EFI PART'
  rev,size,crc,res=struct.unpack_from('<IIII',b,8);assert (rev,size,res)==(0x10000,92,0)
  check=bytearray(b[:size]);struct.pack_into('<I',check,16,0);assert zlib.crc32(check)&0xffffffff==crc
  me,other,first,last=struct.unpack_from('<4Q',b,24);assert me==lba
  e,count,esz,ecrc=struct.unpack_from('<QIII',b,72);assert count==128 and esz==128
  table=d[e*s:e*s+count*esz];assert zlib.crc32(table)&0xffffffff==ecrc
  return (me,other,first,last,b[56:72],table)
 a=header(1);b=header(n-1);assert a[:2]==(1,n-1) and b[:2]==(n-1,1) and a[2:]==b[2:]
 t=a[-1];assert uuid.UUID(bytes_le=t[:16])==uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b') and not any(t[128:])
 p0,p1=struct.unpack_from('<QQ',t,32);assert a[2]<=p0<=p1<=a[3]
 v=d[p0*s:(p0+1)*s];assert v[510:512]==b'\x55\xaa' and v[82:90]==b'FAT32   '
 bps,spc,res,nfat,root,small=struct.unpack_from('<HBHBHH',v,11);assert (bps,spc,nfat,root,small)==(512,1,2,0,0)
 hidden,total,fat=struct.unpack_from('<III',v,28);assert hidden==p0 and total==p1-p0+1
 assert v==d[(p0+6)*s:(p0+7)*s]
 fs=d[(p0+1)*s:(p0+2)*s];assert fs==d[(p0+7)*s:(p0+8)*s] and fs[:4]==b'RRaA' and fs[484:488]==b'rrAa'
 off=(p0+res)*s;fatbytes=d[off:off+fat*s];assert fatbytes==d[off+fat*s:off+fat*s*2]
 data=p0+res+2*fat;count=total-res-2*fat;assert 65525<=count<0x0ffffff0 and len(fatbytes)//4>=count+2
 def cluster(c):
  assert 2<=c<count+2;return d[(data+c-2)*s:(data+c-1)*s]
 def chain(c):
  seen=set();out=[]
  while c<0x0ffffff8:
   assert c not in seen;seen.add(c);out.append(cluster(c));c=struct.unpack_from('<I',fatbytes,4*c)[0]&0xfffffff
  return b''.join(out),seen
 def directory(c,expected):
  raw,ids=chain(c);assert len(ids)==1;found={}
  for i in range(0,len(raw),32):
   e=raw[i:i+32]
   if not e[0]:assert not any(raw[i:]);break
   found[e[:11]]=(e[11],struct.unpack_from('<H',e,20)[0]<<16|struct.unpack_from('<H',e,26)[0],struct.unpack_from('<I',e,28)[0])
  assert set(found)==set(expected);return found
 r=directory(2,[b'PZOS31A    ',b'EFI        ']);assert r[b'EFI        '][0]==0x10
 f=directory(r[b'EFI        '][1],[b'.          ',b'..         ',b'BOOT       ']);assert f[b'BOOT       '][0]==0x10
 g=directory(f[b'BOOT       '][1],[b'.          ',b'..         ',b'BOOTX64 EFI']);attr,head,size=g[b'BOOTX64 EFI'];assert attr==0x20
 raw,used=chain(head);assert len(raw)-size<512 and not any(raw[size:])
 allocated={i for i in range(2,count+2) if struct.unpack_from('<I',fatbytes,4*i)[0]}
 assert allocated==used|{2,r[b'EFI        '][1],f[b'BOOT       '][1]}
 free,nxt=struct.unpack_from('<II',fs,488);assert free==count-len(allocated) and nxt==max(allocated)+1
 return raw[:size],off
def main():
 d=gzip.decompress(Path(sys.argv[1]).read_bytes());want=Path(sys.argv[2]).read_bytes()
 got,off=parse(d);assert got==want
 for i in [512+16,2*512+10,off+4*5]:
  b=bytearray(d);b[i]^=1
  try:parse(b)
  except AssertionError:pass
  else:raise AssertionError(('corruption accepted',i))
 print('PASS primary/backup GPT CRCs, partition, mirrored FAT32, FSInfo, directory chain, byte-exact EFI recovery, 3 corruption refusals')
 print('raw disk bytes',len(d),'sha256',hashlib.sha256(d).hexdigest(),'EFI bytes',len(want),'sha256',hashlib.sha256(want).hexdigest())
if __name__=='__main__':main()
