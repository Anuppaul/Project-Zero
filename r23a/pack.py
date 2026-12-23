"""Reproducible packaging and strict validation of the independent frozen SDK profile."""
import argparse,gzip,hashlib,io,json,os,pathlib,stat,tarfile,tempfile
R=pathlib.Path(__file__).resolve().parent
LIMIT=4*1024*1024
def digest(data):return hashlib.sha256(data).hexdigest()
def catalog():
 raw=(R/'profile.json').read_bytes();doc=json.loads(raw)
 assert doc['profile']=='project-zero-sdk-lab' and doc['version']=='1.0.0'
 entries=doc['entries'];names=[e['path'] for e in entries]
 assert len(names)==len(set(names)) and 'profile.json' not in names
 for e in entries:
  p=pathlib.PurePosixPath(e['path'])
  assert not p.is_absolute() and all(x not in ('','.','..') for x in e['path'].split('/')) and str(p)==e['path']
  assert e['mode'] in (0o644,0o755) and 0<=e['size']<LIMIT
 return raw,{e['path']:e for e in entries}
def canonical(files,modes):
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w',format=tarfile.USTAR_FORMAT) as tar:
  for path,data in sorted(files.items()):
   t=tarfile.TarInfo(path);t.size=len(data);t.mode=modes[path];t.mtime=0;t.uid=t.gid=0;t.uname=t.gname=''
   tar.addfile(t,io.BytesIO(data))
 out=io.BytesIO()
 with gzip.GzipFile(fileobj=out,mode='wb',filename='',mtime=0,compresslevel=9) as z:z.write(buf.getvalue())
 return out.getvalue()
def check_entry(e,data):
 if len(data)!=e['size'] or digest(data)!=e['sha256']:raise ValueError('hash/size mismatch: '+e['path'])
def build():
 raw,entries=catalog();files={'profile.json':raw};modes={'profile.json':0o644}
 for path,e in entries.items():
  source=R.parent/e['source'];data=source.read_bytes();check_entry(e,data);files[path]=data;modes[path]=e['mode']
 return canonical(files,modes)
def verify(blob):
 raw,entries=catalog();expected={**entries,'profile.json':{'path':'profile.json','size':len(raw),'sha256':digest(raw),'mode':0o644}}
 if len(blob)>LIMIT:raise ValueError('compressed limit')
 with gzip.GzipFile(fileobj=io.BytesIO(blob)) as z:plain=z.read(LIMIT+1)
 if len(plain)>LIMIT:raise ValueError('expanded limit')
 files={};modes={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as tar:
  for t in tar:
   if t.name not in expected or t.name in files:raise ValueError('unexpected or duplicate member: '+t.name)
   e=expected[t.name]
   if t.type!=tarfile.REGTYPE or t.mode!=e['mode'] or t.size!=e['size'] or t.uid or t.gid or t.mtime or t.uname or t.gname or t.linkname:raise ValueError('member metadata: '+t.name)
   data=tar.extractfile(t).read();check_entry(e,data);files[t.name]=data;modes[t.name]=t.mode
 if files.keys()!=expected.keys():raise ValueError('incomplete archive')
 if canonical(files,modes)!=blob:raise ValueError('noncanonical archive encoding')
 return files,modes
def read_archive(path):
 with open(path,'rb') as f:return f.read(LIMIT+1)
def extract(blob,dest):
 files,modes=verify(blob) # All bytes verified before namespace writes.
 dest=pathlib.Path(dest);dest.mkdir(mode=0o700,parents=False,exist_ok=False)
 for path,data in sorted(files.items()):
  p=dest/path;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,modes[path])
  with os.fdopen(fd,'wb') as f:f.write(data);os.fchmod(f.fileno(),modes[path])
def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
 for name in ('build','verify','extract'):
  s=sub.add_parser(name);s.add_argument('archive',type=pathlib.Path)
  if name=='extract':s.add_argument('dest',type=pathlib.Path)
 a=p.parse_args()
 if a.cmd=='build':
  blob=build();verify(blob);a.archive.parent.mkdir(exist_ok=True,parents=True)
  with tempfile.NamedTemporaryFile(dir=a.archive.parent,delete=False) as f:
   f.write(blob);name=f.name
  os.replace(name,a.archive)
 else:
  blob=read_archive(a.archive)
  if a.cmd=='verify':verify(blob)
  else:extract(blob,a.dest)
 print(a.cmd,'OK',len(blob),digest(blob))
if __name__=='__main__':main()
