"""External deterministic archive verification and fresh private extraction.
Pins are from an independently trusted release record, not from input.
"""
import argparse,gzip,hashlib,io,json,os,re,shutil,stat,tarfile,zlib
from pathlib import Path,PurePosixPath
VERSION='1.1.0-rc.1-lab'
ARCHIVE='project-zero-dbes-'+VERSION+'-linux-x86_64.tar.gz'
CAP=4*1024*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,msg):
 if not x:raise ValueError(msg)
def pin(x):return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None
def dump(o):return (json.dumps(o,sort_keys=True,indent=2)+'\n').encode()
def safe(name):
 p=PurePosixPath(name)
 return type(name) is str and not p.is_absolute() and p.as_posix()==name and name!='.' and '..' not in p.parts and '.' not in p.parts and re.fullmatch('[A-Za-z0-9._/-]{1,100}',name)
def tar_bytes(files,dirs):
 out=io.BytesIO()
 with tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as t:
  for n,m in sorted(dirs.items()):
   ti=tarfile.TarInfo(n);ti.type=tarfile.DIRTYPE;ti.mode=m;t.addfile(ti)
  for n,(b,m) in sorted(files.items()):
   ti=tarfile.TarInfo(n);ti.size=len(b);ti.mode=m;t.addfile(ti,io.BytesIO(b))
 return out.getvalue()
def validate(raw,archive_pin,manifest_pin):
 require(pin(archive_pin) and pin(manifest_pin),'pin syntax')
 require(len(raw)<=CAP and sha(raw)==archive_pin,'archive identity')
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g:plain=g.read(CAP+1)
 require(len(plain)<=CAP,'expanded bound')
 files={};dirs={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   n=m.name;require(safe(n) and n not in files and n not in dirs and len(files)+len(dirs)<256,'unsafe or repeated member')
   require(m.uid==m.gid==m.mtime==0 and not m.uname and not m.gname and not m.pax_headers and not m.linkname,'metadata')
   if m.type==tarfile.DIRTYPE:
    require(m.mode in (0o700,0o755) and m.size==0,'directory metadata');dirs[n]=m.mode
   else:
    require(m.type==tarfile.REGTYPE and m.mode in (0o644,0o755) and 0<=m.size<=CAP,'file metadata')
    b=t.extractfile(m).read();require(len(b)==m.size,'length');files[n]=(b,m.mode)
 require(tar_bytes(files,dirs)==plain,'noncanonical USTAR')
 require('MANIFEST.json' in files and files['MANIFEST.json'][1]==0o644,'manifest missing')
 mb=files['MANIFEST.json'][0];require(sha(mb)==manifest_pin,'manifest digest')
 manifest=json.loads(mb);require(dump(manifest)==mb,'noncanonical manifest')
 require(manifest['format']=='PZDBES-CANDIDATE-1' and manifest['version']==VERSION and manifest['status']=='unsigned-lab-only' and manifest['target']=='Linux x86-64 SysV 4 KiB','manifest identity')
 require(manifest['root_mode']==0o700,'root mode')
 seen=set()
 for e in manifest['files']:
  n=e['path'];require(n in files and n!='MANIFEST.json' and n not in seen,'manifest file inventory');seen.add(n)
  b,m=files[n];require((len(b),m,sha(b))==(e['size'],e['mode'],e['sha256']),'file identity')
 require(seen|{'MANIFEST.json'}==set(files),'extra files')
 require(len(manifest['directories'])==len(dirs) and {e['path']:e['mode'] for e in manifest['directories']}==dirs,'directory inventory')
 for n in list(dirs)+list(files):
  require(all(str(p) in dirs for p in PurePosixPath(n).parents if str(p)!='.'),'missing parent')
 require(not (set(dirs)&set(files)),'file-dir collision')
 return files,dirs,manifest
def extract(files,dirs,out):
 out=Path(out);out.mkdir(mode=0o700,parents=False,exist_ok=False);out.chmod(0o700)
 try:
  for n in sorted(dirs,key=lambda n:(n.count('/'),n)):
   p=out/n;p.mkdir(mode=0o700);p.chmod(0o700)
  for n,(b,m) in files.items():
   p=out/n
   with p.open('xb') as f:f.write(b)
   p.chmod(m)
  for n,m in dirs.items():(out/n).chmod(m)
  verify_installed(files,dirs,out)
 except BaseException:shutil.rmtree(out);raise
def verify_installed(files,dirs,root):
 root=Path(root);uid=os.geteuid()
 def dircheck(p,m):
  s=p.lstat();require(stat.S_ISDIR(s.st_mode) and s.st_uid==uid and stat.S_IMODE(s.st_mode)==m,'installed directory metadata')
 dircheck(root,0o700)
 expected={n for n in files}|set(dirs);seen=set()
 for p,ds,fs in os.walk(root,followlinks=False):
  base=Path(p)
  for n in ds+fs:
   pth=base/n;rel=pth.relative_to(root).as_posix();require(rel in expected and rel not in seen,'installed inventory');seen.add(rel)
   if rel in dirs:dircheck(pth,dirs[rel])
   else:
    b,m=files[rel];s=pth.lstat();require(stat.S_ISREG(s.st_mode) and s.st_uid==uid and stat.S_IMODE(s.st_mode)==m and s.st_nlink==1 and s.st_size==len(b),'installed file metadata')
    fd=os.open(pth,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
     q=os.fstat(fd);require((q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_nlink,q.st_size)==(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size),'installed identity')
     require(os.pread(fd,len(b)+1,0)==b,'installed bytes')
    finally:os.close(fd)
 require(seen==expected,'installed missing paths')
def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--archive-sha',required=True);p.add_argument('--manifest-sha',required=True);g=p.add_mutually_exclusive_group();g.add_argument('--out',type=Path);g.add_argument('--installed',type=Path);a=p.parse_args()
 try:
  with a.archive.open('rb') as f:raw=f.read(CAP+1)
  files,dirs,m=validate(raw,a.archive_sha,a.manifest_sha)
  if a.out:extract(files,dirs,a.out)
  if a.installed:verify_installed(files,dirs,a.installed)
 except (OSError,ValueError,KeyError,TypeError,tarfile.TarError,EOFError,zlib.error) as e:p.exit(1,f'refused: {e}\n')
 print(f"verified {m['version']}: {len(files)} files, {len(dirs)+1} directories; no execution")
if __name__=='__main__':main()
