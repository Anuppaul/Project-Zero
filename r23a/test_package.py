"""Independent archive corruption/admission checks. All destinations disposable."""
import gzip,io,json,pathlib,tarfile,tempfile,os
import pack
R=pathlib.Path(__file__).resolve().parent
ARCHIVE=R/'dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
checks=0
def ck(c,msg):
 global checks
 assert c,msg;checks+=1
def mutate(files,modes,kind,name=None):
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w',format=tarfile.USTAR_FORMAT) as t:
  for path,data in sorted(files.items()):
   if kind=='missing' and path==name:continue
   i=tarfile.TarInfo(path);i.size=len(data);i.mode=modes[path]
   if path==name:
    if kind=='mode':i.mode^=0o111
    if kind=='owner':i.uid=1
    if kind=='time':i.mtime=1
    if kind=='symlink':i.type=tarfile.SYMTYPE;i.linkname='/etc/passwd';i.size=0;data=b''
    if kind=='hardlink':i.type=tarfile.LNKTYPE;i.linkname='ABI.md';i.size=0;data=b''
   t.addfile(i,io.BytesIO(data))
   if kind=='duplicate' and path==name:t.addfile(i,io.BytesIO(data))
  extra={'traversal':'../escape','absolute':'/escape','extra':'extra','alias':'./ABI.md','dotdot':'docs/../ABI.md'}
  if kind in extra:
   i=tarfile.TarInfo(extra[kind]);i.size=1;t.addfile(i,io.BytesIO(b'x'))
 out=io.BytesIO()
 with gzip.GzipFile(fileobj=out,mode='wb',filename='',mtime=0,compresslevel=9) as z:z.write(buf.getvalue())
 return out.getvalue()
def rejected(blob,dest,label):
 try:pack.extract(blob,dest)
 except (ValueError,OSError,EOFError,tarfile.TarError):ck(not dest.exists(),label+' rejected before destination creation')
 else:raise AssertionError(label+' accepted')
def main():
 blob=ARCHIVE.read_bytes();files,modes=pack.verify(blob)
 ck(pack.build()==blob and pack.build()==blob,'two deterministic rebuilds byte-match published archive')
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);dest=t/'sdk';pack.extract(blob,dest)
  for p,data in files.items():
   f=dest/p;ck(f.read_bytes()==data and (f.stat().st_mode&0o777)==modes[p],'exact extracted file/mode '+p)
  for name in files:
   changed=dict(files);v=bytearray(changed[name]);v[-1]^=1;changed[name]=bytes(v)
   rejected(pack.canonical(changed,modes),t/'bad','single-byte mutation '+name)
  for kind in ('missing','duplicate','mode','owner','time','symlink','hardlink','traversal','absolute','extra','alias','dotdot'):
   rejected(mutate(files,modes,kind,'ABI.md'),t/'bad',kind)
  rejected(blob[:-1],t/'bad','truncated gzip')
  rejected(blob+b'junk',t/'bad','trailing garbage')
  rejected(gzip.compress(b'x'*(pack.LIMIT+1),mtime=0),t/'bad','expanded bound')
  rejected(b'x'*(pack.LIMIT+1),t/'bad','compressed bound')
  rejected(gzip.compress(gzip.decompress(blob),mtime=999),t/'bad','noncanonical gzip metadata')
  try:pack.extract(blob,dest)
  except FileExistsError:ck(all((dest/p).read_bytes()==v for p,v in files.items()),'existing destination unchanged')
  else:raise AssertionError('existing destination overwritten')
 print('TOTAL',checks,'packaging assertions')
if __name__=='__main__':main()
