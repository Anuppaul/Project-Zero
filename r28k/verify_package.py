"""External strict independent archive verifier; no runtime installation."""
import argparse,gzip,hashlib,io,json,re,stat,os,tarfile,zlib
from pathlib import Path,PurePosixPath
VERSION='1.1.0-lab.1'
DEST='project-zero-dbes-control-'+VERSION+'-linux-x86_64'
ARCHIVE=DEST+'.tar.gz'
CAP=4*1024*1024
NATIVE={'native/dbes-deploy-rc2','native/dbes-deploy','native/dbes-recovery','native/dbes-transition-11','author/dbes-author-lease'}
HOST={'author/author.py','author/server.py','author/host_gate.py','author/transport.py'}
PAYLOADS={'payloads/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz','payloads/project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64.tar.gz'}
DOCS={'README.md','LICENSE','NOTICE','author/requirements.txt','docs/R28-G-ABI.md','docs/R28-H-ABI.md','docs/R28-H-DEPENDENCIES.md','docs/R28-J-ABI.md','docs/R28-J-DEPENDENCIES.md'}
EXPECTED=NATIVE|HOST|PAYLOADS|DOCS
ROOT_PUB='2628d9c7df540cc05231aa0001c1fa8b0d71a2c0340791d6d4d7b9f4d9d93e34'
PINS={'payloads/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz':'1362c6ee85e27506fa15da373470dffd3a466d175774afddea5bd4476a26eb64','payloads/project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64.tar.gz':'b77cff878928e07b3e9765427eac20acdc06162902370d5b5ffdf435307815d5'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
def pin(x):return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None
def dump(o):return (json.dumps(o,sort_keys=True,indent=2)+'\n').encode()
def safe(n):
 if type(n) is not str or not re.fullmatch('[A-Za-z0-9._/-]{1,100}',n):return False
 p=PurePosixPath(n);return not p.is_absolute() and p.as_posix()==n and n!='.' and '..' not in p.parts and '.' not in p.parts
def tar_bytes(files,dirs):
 out=io.BytesIO()
 with tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as t:
  for n,m in sorted(dirs.items()):
   ti=tarfile.TarInfo(n);ti.type=tarfile.DIRTYPE;ti.mode=m;t.addfile(ti)
  for n,(b,m) in sorted(files.items()):
   ti=tarfile.TarInfo(n);ti.size=len(b);ti.mode=m;t.addfile(ti,io.BytesIO(b))
 return out.getvalue()
def validate(raw,archive_pin,manifest_pin):
 need(pin(archive_pin) and pin(manifest_pin),'pin syntax')
 need(len(raw)<=CAP and sha(raw)==archive_pin,'archive identity')
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g:plain=g.read(CAP+1)
 need(len(plain)<=CAP,'expanded bound')
 files={};dirs={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   n=m.name;need(safe(n) and n not in files and n not in dirs and len(files)+len(dirs)<64,'unsafe/repeated member')
   need(m.uid==m.gid==m.mtime==0 and not m.uname and not m.gname and not m.pax_headers and not m.linkname,'metadata')
   if m.type==tarfile.DIRTYPE:
    need(m.mode==0o700 and m.size==0,'dir metadata');dirs[n]=m.mode
   else:
    need(m.type==tarfile.REGTYPE and m.mode==(0o755 if n in NATIVE else 0o644) and 0<=m.size<=CAP,'file metadata')
    b=t.extractfile(m).read();need(len(b)==m.size,'member length');files[n]=(b,m.mode)
 need(tar_bytes(files,dirs)==plain,'noncanonical USTAR')
 need(set(files)==EXPECTED|{'MANIFEST.json'},'fixed inventory')
 expected_dirs={str(p):0o700 for n in files for p in PurePosixPath(n).parents if str(p)!='.'}
 need(dirs==expected_dirs,'fixed directory inventory')
 mb=files['MANIFEST.json'][0];need(sha(mb)==manifest_pin,'manifest pin')
 m=json.loads(mb);need(dump(m)==mb,'noncanonical manifest')
 need(m['format']=='PZDBES-CONTROL-1' and m['version']==VERSION and m['status']=='digest-pinned-public-lab-only' and m['target']=='Linux x86-64 SysV 4 KiB' and m['root_mode']==0o700 and m['lab_root_public']==ROOT_PUB,'manifest identity')
 need(m['payloads']==PINS,'payload inventory')
 need(m['directories']==[dict(path=n,mode=mode) for n,mode in sorted(dirs.items())],'directory manifest')
 need(len(m['files'])==len(EXPECTED),'manifest count')
 seen=set()
 for e in m['files']:
  n=e['path'];need(n in EXPECTED and n not in seen,'manifest file');seen.add(n)
  b,mode=files[n];kind='native-elf' if n in NATIVE else 'optional-host-python' if n in HOST else 'frozen-payload' if n in PAYLOADS else 'documentation'
  need((len(b),mode,sha(b),kind)==(e['size'],e['mode'],e['sha256'],e['kind']),'manifest bytes')
  need(type(e['source']) is str and bool(e['source']),'provenance')
  if n in NATIVE:need(b[:7]==b'\x7fELF\x02\x01\x01','native ELF')
  if n in PAYLOADS:need(sha(b)==PINS[n],'frozen payload')
 need(seen==EXPECTED,'manifest inventory')
 return files,dirs,m,plain
def verify_installed(files,dirs,root):
 root=Path(root);uid=os.geteuid()
 def directory(p,mode):
  s=p.lstat();need(stat.S_ISDIR(s.st_mode) and s.st_uid==uid and stat.S_IMODE(s.st_mode)==mode,'directory metadata')
 directory(root,0o700);seen=set()
 for dp,ds,fs in os.walk(root,followlinks=False):
  for n in ds+fs:
   p=Path(dp)/n;rel=p.relative_to(root).as_posix();need(rel in files or rel in dirs,'extra member');need(rel not in seen,'duplicate member');seen.add(rel)
   if rel in dirs:directory(p,dirs[rel]);continue
   b,mode=files[rel];s=p.lstat();need(stat.S_ISREG(s.st_mode) and s.st_uid==uid and stat.S_IMODE(s.st_mode)==mode and s.st_size==len(b) and s.st_nlink==1,'file metadata')
   fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
   try:
    q=os.fstat(fd);need((q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_size,q.st_nlink)==(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_size,s.st_nlink),'file identity')
    need(os.pread(fd,len(b)+1,0)==b,'file bytes')
    z=os.fstat(fd);need((z.st_mtime_ns,z.st_ctime_ns,z.st_size)==(q.st_mtime_ns,q.st_ctime_ns,q.st_size),'file changed')
   finally:os.close(fd)
 need(seen==set(files)|set(dirs),'missing member')
def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--archive-sha',required=True);p.add_argument('--manifest-sha',required=True);p.add_argument('--installed',type=Path);a=p.parse_args()
 try:
  with a.archive.open('rb') as f:raw=f.read(CAP+1)
  files,dirs,m,_=validate(raw,a.archive_sha,a.manifest_sha)
  if a.installed:verify_installed(files,dirs,a.installed)
 except (OSError,ValueError,TypeError,KeyError,EOFError,tarfile.TarError,zlib.error) as e:p.exit(1,'refused: '+str(e)+'\n')
 print(f'verified detached {m["version"]}: {len(files)} files / {len(dirs)+1} directories; no execution')
if __name__=='__main__':main()
