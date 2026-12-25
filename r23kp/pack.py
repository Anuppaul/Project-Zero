"""External reproducible distribution layout; never a native runtime dependency."""
import argparse,gzip,io,pathlib,tarfile,sys
from catalog import R,ROOT,VERSION,NAME,BASENAME,ARCHIVE,PARENT,sha,canonical,catalog,directories,entries
from layout import layout
LIMIT=2*1024*1024
def files():
 p=catalog();v=layout(p,len(layout(p,0)))
 p['bin/verify-kit']=(v,0o755,'r23kp native layout; pinned R23-A sha256.bin')
 return p
def build():
 f=files();dirs=directories(f);out=io.BytesIO()
 with tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as t:
  for d in dirs:
   name=BASENAME+('/'+d if d else '');i=tarfile.TarInfo(name);i.type=tarfile.DIRTYPE;i.mode=0o700;i.mtime=i.uid=i.gid=0;i.uname=i.gname='';t.addfile(i)
  for name,(b,m,_) in sorted(f.items()):
   i=tarfile.TarInfo(BASENAME+'/'+name);i.type=tarfile.REGTYPE;i.mode=m;i.size=len(b);i.mtime=i.uid=i.gid=0;i.uname=i.gname='';t.addfile(i,io.BytesIO(b))
 plain=out.getvalue();buf=io.BytesIO()
 with gzip.GzipFile(fileobj=buf,mode='wb',mtime=0,filename='',compresslevel=9) as z:z.write(plain)
 blob=buf.getvalue()
 descriptor={'schema':'PZ-SDK-LIFECYCLE-RELEASE-1','name':NAME,'version':VERSION,'source_commit':PARENT,'source_commit_scope':'published upstream component/ABI parent, new kit artifacts built by R23-K-P','archive':{'name':ARCHIVE,'bytes':len(blob),'sha256':sha(blob),'ustar_bytes':len(plain),'ustar_sha256':sha(plain)},'members':entries(f),'directories':[{'path':d or '.','mode':'0700'} for d in dirs],'integrity':'checksum only; no production signature'}
 return blob,canonical(descriptor),(sha(blob)+'  '+ARCHIVE+'\n').encode()
def verify(blob,descriptor,sums):
 expected=build()
 if len(blob)>LIMIT or (blob,descriptor,sums)!=expected:raise ValueError('noncanonical kit, descriptor or checksum')
 return True
def extract_verified(blob,descriptor,sums,dest):
 verify(blob,descriptor,sums)
 # Only known pinned files, never extract unknown archive members. Create fresh root exclusively.
 f=files();dest=pathlib.Path(dest);dest.mkdir(mode=0o700,parents=False,exist_ok=False);dest.chmod(0o700)
 for d in directories(f)[1:]:
  p=dest/d;p.mkdir(mode=0o700);p.chmod(0o700)
 import os
 for n,(b,m,_) in sorted(f.items()):
  fd=os.open(dest/n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,m)
  with os.fdopen(fd,'wb') as o:o.write(b);os.fchmod(o.fileno(),m)
def main():
 pa=argparse.ArgumentParser();pa.add_argument('mode',choices=('build','verify','extract'));pa.add_argument('dist',type=pathlib.Path);pa.add_argument('dest',type=pathlib.Path,nargs='?');a=pa.parse_args()
 names=(ARCHIVE,'release.json','SHA256SUMS')
 if a.mode=='build':
  if a.dest:pa.error('unexpected dest')
  a.dist.mkdir(parents=True,exist_ok=True);items=build()
  for n,b in zip(names,items):(a.dist/n).write_bytes(b)
 else:
  items=tuple((a.dist/n).read_bytes() for n in names)
  if a.mode=='extract':
   if not a.dest:pa.error('dest required')
   extract_verified(*items,a.dest)
  else:
   if a.dest:pa.error('unexpected dest')
   verify(*items)
 print(a.mode,'OK',len(items[0]),sha(items[0]))
if __name__=='__main__':main()
