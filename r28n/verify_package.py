"""External strict host-overlay archive verifier; no execution, extraction or installation."""
import argparse,gzip,hashlib,importlib.util,io,json,pathlib,re,tarfile,zlib
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('_control_verifier',ROOT/'r28k/verify_package.py')
K=importlib.util.module_from_spec(spec);spec.loader.exec_module(K)
VERSION='1.1.0-lab.1'
DEST='project-zero-dbes-host-overlay-'+VERSION+'-linux-x86_64'
ARCHIVE=DEST+'.tar.gz'
SOURCE_COMMIT='d62d96260ccda83b79b9ee82e1a59cf982375e92'
CAP=1024*1024
COMPAT={
 'control_archive':'project-zero-dbes-control-1.1.0-lab.1-linux-x86_64.tar.gz',
 'control_archive_sha256':'0a6d6d407bd81bce4794ff333b1da00bda9d36dcde712416f771af900cd8d3c7',
 'control_manifest_sha256':'f5051e35228122080bdbe66ae4dcc56154d776b3f2d72c2fedfa174e61968c58',
 'dispatcher_sha256':'972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749',
 'dispatcher_bytes':25357,'active_profile':'project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64',
 'active_archive_sha256':'b77cff878928e07b3e9765427eac20acdc06162902370d5b5ffdf435307815d5',
 'snapshot_bytes':712,'author_protocols':['PZ-AUTHOR/1','PZ-AUTHOR/2'],
 'mcp_optional':'mcp==1.29.0','trust':'digest-pinned-public-lab-only',
}
SOURCES={**{'host/'+n:'r28m/'+n for n in ('author.py','host_gate.py','server.py','transport.py','requirements.txt')},
 'r28l/dbes-control-run':'r28l/dbes-control-run',
 'docs/R28-M-ABI.md':'r28m/ABI.md','docs/R28-M-DEPENDENCIES.md':'r28m/DEPENDENCIES.md','docs/R28-L-ABI.md':'r28l/ABI.md',
 'README.md':'r28n/PACKAGE.md',
 'LICENSE':'r28k/dist/'+COMPAT['control_archive']+'!LICENSE',
 'NOTICE':'r28k/dist/'+COMPAT['control_archive']+'!NOTICE'}
EXPECTED=set(SOURCES)|{'MANIFEST.json'}
DIRS={'docs':0o700,'host':0o700,'r28l':0o700}
EXE='r28l/dbes-control-run'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def dump(o):return (json.dumps(o,sort_keys=True,indent=2)+'\n').encode()
def mode(n):return 0o755 if n==EXE else 0o644
def kind(n):return 'native-elf' if n==EXE else 'optional-host-python' if n.endswith('.py') else 'documentation-or-dependency'
def source_bytes(n):
 src=SOURCES[n]
 if '!' in src:
  path,member=src.split('!',1);data=(ROOT/path).read_bytes();need(sha(data)==COMPAT['control_archive_sha256'],'control archive source pin')
  with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t:return t.extractfile(member).read()
 return (ROOT/src).read_bytes()
def pins():
 result=json.loads((R/'SOURCE-PINS.json').read_bytes())
 need(set(result)==set(SOURCES) and all(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) for x in result.values()),'source pin inventory')
 return result
def manifest(files):
 return dict(format='PZDBES-HOST-OVERLAY-1',version=VERSION,status='digest-pinned-public-lab-only',target='Linux x86-64 SysV 4 KiB',root_mode=0o700,
  source_commit=SOURCE_COMMIT,compatibility=COMPAT,directories=[dict(path=n,mode=m) for n,m in sorted(DIRS.items())],
  files=[dict(path=n,size=len(files[n][0]),mode=mode(n),sha256=sha(files[n][0]),kind=kind(n),source=SOURCES[n]) for n in sorted(SOURCES)])
def tar_bytes(files,dirs):return K.tar_bytes(files,dirs)
def compress(plain):
 out=io.BytesIO()
 with gzip.GzipFile(filename='',mode='wb',fileobj=out,mtime=0,compresslevel=9) as gz:gz.write(plain)
 return out.getvalue()
def validate(raw,archive_pin,manifest_pin):
 need(type(archive_pin) is str and re.fullmatch('[0-9a-f]{64}',archive_pin) and type(manifest_pin) is str and re.fullmatch('[0-9a-f]{64}',manifest_pin),'pin syntax')
 need(len(raw)<=CAP and sha(raw)==archive_pin,'archive identity')
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:plain=gz.read(CAP+1)
 need(len(plain)<=CAP,'expanded bound')
 need(compress(plain)==raw,'noncanonical gzip')
 files={};dirs={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   n=m.name;need(n in EXPECTED|set(DIRS) and n not in dirs and n not in files,'fixed inventory')
   need(m.uid==m.gid==m.mtime==0 and not m.uname and not m.gname and not m.pax_headers and not m.linkname,'metadata')
   if m.type==tarfile.DIRTYPE:
    need(n in DIRS and m.mode==DIRS[n] and m.size==0,'directory metadata');dirs[n]=m.mode
   else:
    need(n in EXPECTED and m.type==tarfile.REGTYPE and m.mode==mode(n) and 0<=m.size<=CAP,'member metadata')
    b=t.extractfile(m).read();need(len(b)==m.size,'member length');files[n]=(b,m.mode)
 need(set(files)==EXPECTED and dirs==DIRS,'inventory')
 need(tar_bytes(files,dirs)==plain,'noncanonical USTAR')
 mb=files['MANIFEST.json'][0];need(sha(mb)==manifest_pin,'manifest pin')
 need(mb==dump(manifest(files)),'manifest exact schema and compatibility')
 expected=pins()
 for n in SOURCES:need(sha(files[n][0])==expected[n],'frozen source pin '+n)
 b=files[EXE][0];need(len(b)==COMPAT['dispatcher_bytes'] and sha(b)==COMPAT['dispatcher_sha256'] and b[:7]==b'\x7fELF\x02\x01\x01','dispatcher identity')
 need(files['host/requirements.txt'][0]==(COMPAT['mcp_optional']+'\n').encode(),'optional dependency')
 return files,dirs,json.loads(mb),plain
def verify_installed(files,dirs,root):K.verify_installed(files,dirs,root)
def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=pathlib.Path);p.add_argument('--archive-sha',required=True);p.add_argument('--manifest-sha',required=True);p.add_argument('--installed',type=pathlib.Path);a=p.parse_args()
 try:
  with a.archive.open('rb') as f:raw=f.read(CAP+1)
  files,dirs,m,_=validate(raw,a.archive_sha,a.manifest_sha)
  if a.installed:verify_installed(files,dirs,a.installed)
 except (OSError,ValueError,TypeError,KeyError,EOFError,tarfile.TarError,zlib.error) as e:p.exit(1,'refused: '+str(e)+'\n')
 print(f'verified detached host overlay {m["version"]}: {len(files)} files / {len(dirs)+1} directories; no execution')
if __name__=='__main__':main()
