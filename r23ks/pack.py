"""External deterministic outer release construction and verification."""
import gzip,hashlib,io,json,os,pathlib,sys,tarfile
from layout import *
PARENT='4efe631d55d2347b04448c5a51a15528d8ed23c5'
BASENAME='project-zero-deployment-lab-1.0.0-linux-x86_64';ARCHIVE=BASENAME+'.tar.gz'
KP='project-zero-sdk-lifecycle-lab-1.0.0-linux-x86_64.tar.gz'
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return (json.dumps(x,sort_keys=True,indent=2,ensure_ascii=True)+'\n').encode()
def pinned(path,d,n=None):
 b=(ROOT/path).read_bytes()
 if sha(b)!=d or (n is not None and len(b)!=n):raise ValueError('pin mismatch '+path)
 return b
def files():
 f={}
 def add(n,b,m,s):f[n]=(b,m,s)
 add('bin/deploy-native',layout(),0o755,'R23-K-S literal layout')
 add('payload/'+KP,pinned('r23kp/dist/'+KP,'455838925bbe7f7b96d13e8ac15a618f622cc38992ce284ec20db4e358542dbc',146441),0o644,'frozen R23-K-P archive')
 for fname,d in [('release.json','e62b8fdc9a280c081d01e958ade357865c775f4e9a3cf8412641444485dfd461'),('SHA256SUMS','516b175b4749b17ac75cbbb817660049793db6f8d5683588dbc3737b6493c1e3')]:add('payload/'+fname,pinned('r23kp/dist/'+fname,d),0o644,'frozen R23-K-P metadata')
 for n,d in [('KQ','34fbb8f63a4d8da08f6580a838b408e3e37dd3cb143fed83f9970d08b30a58d0'),('KR','c99c2e8f92529c278d9f30dd8e3b834e77e918c27dcc1410e27e8fe770cc5bf9')]:add('docs/'+n+'-ABI.md',pinned('r23'+n.lower()+'/ABI.md',d),0o644,'frozen '+n+' ABI')
 for n,d in [('LICENSE','cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30'),('NOTICE','99d500520ff4d695c00d1fb81c19d0cf011ab62cd0b15dc5e0044226803414d4')]:add(n,pinned('r23kp/inputs/'+n,d),0o644,'frozen repository license metadata')
 with tarfile.open(fileobj=io.BytesIO(f['payload/'+KP][0]),mode='r:gz') as t:
  root=KP.removesuffix('.tar.gz')
  for n in ('licenses/README.md','licenses/CC-BY-4.0.txt'):add(n,t.extractfile(root+'/'+n).read(),0o644,'frozen KP license map')
 add('README.md',(R/'KIT-README.md').read_bytes(),0o644,'R23-K-S usage')
 add('ABI.md',(R/'ABI.md').read_bytes(),0o644,'R23-K-S ABI')
 manifest=dict(schema='PZ-DEPLOYMENT-LAB-1',version='1.0.0',platform='Linux x86-64',status='laboratory-only',source_parent=PARENT,components=[dict(id=k,path=v[0],bytes=v[1],sha256=v[2]) for k,v in PINS.items()],dispatch=DISPATCH,local=list(LOCAL),report='PZKR001',kernel_features=['close_range','memfd_create executable seals 0x3f','execveat','pidfd','timerfd','renameat2 RENAME_NOREPLACE','flock','fsync'],native_runtime_external_dependencies=[],downstream_sdk_signed_install_dependencies=['/lib64/ld-linux-x86-64.so.2','libc.so.6','libsodium.so.23'],downstream_scope='frozen inherited R23-E dynamic signature component; system libraries separately supplied, not bundled; R23-B profile verifier requires procfs (/proc/self/fd)',integrity='trusted external checksum only, not production signing',members=entries(f))
 add('manifest.json',canonical(manifest),0o644,'canonical deployment capability manifest')
 return f
def entries(f):return [dict(path=n,bytes=len(b),mode=f'{m:04o}',sha256=sha(b),source=s) for n,(b,m,s) in sorted(f.items())]
def directories(f):
 d={''}
 for n in f:
  for p in pathlib.PurePosixPath(n).parents:d.add('' if str(p)=='.' else str(p))
 return sorted(d,key=lambda x:(x.count('/') if x else -1,x))
def build():
 f=files();d=directories(f);out=io.BytesIO()
 with tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as t:
  for n in d:
   i=tarfile.TarInfo(BASENAME+('/'+n if n else ''));i.type=tarfile.DIRTYPE;i.mode=0o700;i.mtime=i.uid=i.gid=0;i.uname=i.gname='';t.addfile(i)
  for n,(b,m,s) in sorted(f.items()):
   i=tarfile.TarInfo(BASENAME+'/'+n);i.type=tarfile.REGTYPE;i.mode=m;i.size=len(b);i.mtime=i.uid=i.gid=0;i.uname=i.gname='';t.addfile(i,io.BytesIO(b))
 plain=out.getvalue();out=io.BytesIO()
 with gzip.GzipFile(fileobj=out,mode='wb',mtime=0,filename='',compresslevel=9) as g:g.write(plain)
 b=out.getvalue();doc=dict(schema='PZ-DEPLOYMENT-RELEASE-1',version='1.0.0',source_parent=PARENT,archive=dict(name=ARCHIVE,bytes=len(b),sha256=sha(b),ustar_bytes=len(plain),ustar_sha256=sha(plain)),members=entries(f),directories=[{'path':x or '.','mode':'0700'} for x in d],integrity='checksum only, not production signing')
 return b,canonical(doc),(sha(b)+'  '+ARCHIVE+'\n').encode()
def verify(items):
 if len(items)!=3 or len(items[0])>2*1024*1024 or tuple(items)!=build():raise ValueError('noncanonical release')
def extract(items,dest):
 verify(items);f=files();dest.mkdir(mode=0o700);dest.chmod(0o700)
 for n in directories(f)[1:]:q=dest/n;q.mkdir(mode=0o700);q.chmod(0o700)
 for n,(b,m,_) in f.items():
  fd=os.open(dest/n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,m)
  with os.fdopen(fd,'wb') as o:o.write(b);os.fchmod(o.fileno(),m)
def main():
 names=(ARCHIVE,'release.json','SHA256SUMS');mode=sys.argv[1];dest=pathlib.Path(sys.argv[2])
 if mode=='build':
  dest.mkdir(parents=True,exist_ok=True);data=build()
  for n,b in zip(names,data):(dest/n).write_bytes(b)
 else:
  data=tuple((dest/n).read_bytes() for n in names);verify(data)
  if mode=='extract':extract(data,pathlib.Path(sys.argv[3]))
  elif mode!='verify':raise ValueError('mode')
 print(mode,'OK',len(data[0]),sha(data[0]))
if __name__=='__main__':main()
