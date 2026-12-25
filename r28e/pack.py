"""External deterministic RC2 creation from independently pinned RC1 and R28-D artifacts."""
import gzip,hashlib,io,json,tarfile,importlib.util,pathlib,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
VERSION='1.0.0-rc.2-lab';NAME='project-zero-dbes-'+VERSION+'-linux-x86_64';PARENT='610de7474ec5fd4fc0182e3b9d8bc8c9b4940f1d';ARCHIVE=NAME+'.tar.gz'
def load(path,name):
 s=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
A=load('r28b/catalog.py','_a');V=load('r28a/verify_release.py','_v1')
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def jsonbytes(d):return (json.dumps(d,indent=2,sort_keys=True)+'\n').encode()
def build():
 comp=A.bundle()[0];old,_,m=V.check_archive(comp,A.CHASH)
 files={};rows=[]
 def add(path,b,mode,group,origin,license):
  assert path not in files;files[path]=(b,mode);rows.append(dict(path=path,size=len(b),sha256=sha(b),mode=mode,group=group,origin=origin,license=license))
 exclude={'README.md','DEPENDENCIES.md','RELEASE-GATES.md','r27a/HOSTS.md'}
 for e in m['files']:
  p=e['path']
  if e['group']=='host' or p in exclude:continue
  b,mode=old[p];add(p,b,mode,e['group'],dict(commit=PARENT,archive_sha256=A.CHASH,member=p),e['license'])
 table={line.split(None,1)[1].removeprefix('*'):line.split()[0] for line in (ROOT/'r28d/SHA256SUMS').read_text().splitlines()}
 for n in ('author.py','server.py','host_gate.py','transport.py','legacy_contract.py','dbes-host-gate','ABI.md','SECURITY.md','run/optional-mcp-observed-versions.txt'):
  b=(ROOT/'r28d'/n).read_bytes();assert sha(b)==table[n]
  native=n=='dbes-host-gate';doc=n.endswith(('.md','.txt'))
  add('host/'+pathlib.Path(n).name,b,0o755 if native else 0o644,'native' if native else 'documentation' if doc else 'host',dict(commit=PARENT,path='r28d/'+n,blob_sha=blob(b)),'CC-BY-4.0' if doc else 'Apache-2.0')
 b=old['r24b/requirements.txt'][0];add('host/requirements.txt',b,0o644,'host',dict(commit=PARENT,archive_sha256=A.CHASH,member='r24b/requirements.txt'),'Apache-2.0')
 for src,dst in [('PACKAGE-README.md','README.md'),('DEPENDENCIES.md','DEPENDENCIES.md'),('RELEASE-GATES.md','RELEASE-GATES.md')]:
  b=(R/src).read_bytes();add(dst,b,0o644,'documentation',dict(milestone='R28-E',path='r28e/'+src),'CC-BY-4.0')
 rows.sort(key=lambda x:x['path']);totals={}
 for e in rows:
  t=totals.setdefault(e['group'],dict(files=0,bytes=0));t['files']+=1;t['bytes']+=e['size']
 manifest=dict(format='PZ-DIST/1',name=NAME,version=VERSION,status='lab successor candidate; not production signed',target='Linux x86-64 4 KiB pages',parent_commit=PARENT,files=rows,totals=totals)
 files['MANIFEST.json']=(jsonbytes(manifest),0o644);files['SHA256SUMS']=(''.join(f'{sha(b)}  {p}\n' for p,(b,_) in sorted(files.items()))).encode(),0o644
 dirs={NAME}
 for p in files:dirs.update(str(d) for d in (pathlib.Path(NAME)/p).parents if str(d)!='.')
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w',format=tarfile.USTAR_FORMAT) as t:
  for p in sorted(dirs):
   x=tarfile.TarInfo(p);x.type=tarfile.DIRTYPE;x.mode=0o700 if p==NAME else 0o755;t.addfile(x)
  for p,(b,mode) in sorted(files.items()):
   x=tarfile.TarInfo(NAME+'/'+p);x.mode=mode;x.size=len(b);t.addfile(x,io.BytesIO(b))
 raw=buf.getvalue();buf=io.BytesIO()
 with gzip.GzipFile(filename='',mode='wb',fileobj=buf,mtime=0,compresslevel=9) as g:g.write(raw)
 archive=buf.getvalue()
 summary=dict(version=VERSION,parent_commit=PARENT,archive=ARCHIVE,archive_sha256=sha(archive),archive_bytes=len(archive),expanded_sha256=sha(raw),expanded_bytes=len(raw),manifest_sha256=sha(files['MANIFEST.json'][0]),file_count=len(files),directory_count=len(dirs),installed_file_bytes=sum(len(x[0]) for x in files.values()),totals=totals,status=manifest['status'])
 return archive,summary,files
if __name__=='__main__':
 a,s,f=build();d=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'dist';d.mkdir(exist_ok=True)
 (d/ARCHIVE).write_bytes(a);(d/'release.json').write_bytes(jsonbytes(s));(d/'SHA256SUMS').write_text(f'{sha(a)}  {ARCHIVE}\n');print(json.dumps(s,indent=2))
