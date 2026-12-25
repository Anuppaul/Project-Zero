"""External deterministic distribution creation; no native instructions or runtime orchestration."""
import gzip,hashlib,io,json,stat,tarfile
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
VERSION='1.0.0-rc.1-lab';NAME='project-zero-dbes-'+VERSION+'-linux-x86_64';PARENT='c21b977b4d68d9890f7bb613758352b9e10bdb5b'
ARCHIVE=NAME+'.tar.gz'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def jsonbytes(d):return (json.dumps(d,indent=2,sort_keys=True)+'\n').encode()
def prior(path):
 p=ROOT/path;verify=ROOT/path.split('/')[0]/'SHA256SUMS'
 if verify.exists():
  rel=path.split('/',1)[1];table={line.split(None,1)[1].removeprefix('*').removeprefix('./'):line.split()[0] for line in verify.read_text().splitlines() if line.strip()}
  assert table.get(rel)==sha(p.read_bytes()),('upstream hash mismatch',path)
 elif path=='framework/bridge.py':assert blob(p.read_bytes())=='d7a1c215518ac92c46866534aeaa85d6896243b8'
 else:raise AssertionError('unverified source '+path)
 return p.read_bytes()
NATIVE=[
 'r25g/pz-core','r26a/pz-sdk','r24a/pz-decode','r24a/app/logcount-v2','r24b/app/byteaudit-v2',
 'r24c/app/notevault-v2','r25g/fixtures/streamdigest-v2.elf','r26a/fixtures/v10.elf','r26b/fixtures/relay.elf',
 'r26c/fixtures/mirror.elf','r27a/fixtures/v2.elf','r24d/fixtures/v2.elf']
HOST=['r27a/author.py','r27a/server.py','r24b/server.py','r24b/client.py','r24b/requirements.txt','r24a/transport.py','framework/bridge.py']
DOCS=['r25g/ABI.md','r25g/manifest.json','r25b/ABI.md','r25c/ABI.md','r25d/ABI.md','r24a/ABI.md','r24a/app/SPEC.md','r24b/app/SPEC.md','r24c/app/SPEC.md','r26a/ABI.md','r26a/inventory.json','r26b/ABI.md','r26b/services.json','r26c/ABI.md','r27a/ABI.md','r27a/MODEL.md','r27a/HOSTS.md','r24d/ABI.md']
FIXTURES=[
 'r25g/fixtures/forward.pzir','r25g/fixtures/forward.pzp','r25g/fixtures/reverse.pzp',
 'r26a/fixtures/catalog.pzc','r26a/fixtures/v10.pzs','r26b/fixtures/services.pzc','r26b/fixtures/relay.pzs','r26c/fixtures/mirror.pzs',
 'r27a/fixtures/v1.pzs','r27a/fixtures/v2.pzs','r27a/fixtures/forward.pzp','r27a/fixtures/reverse.pzp',
 'r24d/fixtures/v1.pzs','r24d/fixtures/v2.pzs','r24d/fixtures/forward.pzp','r24d/fixtures/reverse.pzp',
 'r24a/app/logcount-v2.pzb','r24b/app/byteaudit-v2.json','r24c/app/notevault-v2.json']
RAW=['r26b/fixtures/'+n+'.bin' for n in ('read_some','write_all','pread_some','pwrite_some','monotonic_ns','wait_fd_until')]
SDK_FILES=['bin/'+n for n in ('store-get','store-commit','store-check','store-recover','store-snapshot','local-exchange')]+['lib/'+n for n in ('sha256.bin','resolver.bin','loader.bin','network-sdk-v1.0.bin','network-sdk-v1.1.bin')]
def make_payload():
 files={};rows=[]
 def add(path,b,mode,group,origin,license='Apache-2.0'):
  assert path not in files;files[path]=(b,mode);rows.append(dict(path=path,size=len(b),sha256=sha(b),mode=mode,group=group,origin=origin,license=license))
 for group,paths in [('native',NATIVE),('host',HOST),('documentation',DOCS),('authoring-data',FIXTURES),('raw-sdk',RAW)]:
  for path in paths:
   b=prior(path);add(path,b,0o755 if group=='native' else 0o644,group,dict(commit=PARENT,path=path,blob_sha=blob(b)), 'CC-BY-4.0 or specific upstream notice' if group=='documentation' and path.endswith('.md') else 'Apache-2.0')
 # exact parent license text/notice and protocol, captured through repository connector at verified blob identities
 for item in json.loads((R/'upstream/pins.json').read_text()):
  path=item['path'];b=(R/'upstream'/path).read_bytes();assert blob(b)==item['blob_sha']
  add(path,b,0o644,'license' if path!='framework/PROTOCOL.md' else 'documentation',dict(commit=PARENT,path=path,blob_sha=item['blob_sha']),'original text terms / upstream notice')
 # Exact originally verified R23-A archive members; profile enumerates digest, size, mode.
 archive=ROOT/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
 profile=json.loads((ROOT/'r23a/profile.json').read_text());index={e['path']:e for e in profile['entries']}
 with tarfile.open(archive,'r:gz') as t:
  for n in SDK_FILES+['ABI.md','DEPENDENCIES.md','profile.json']:
   m=t.getmember(n);b=t.extractfile(m).read();assert m.isfile()
   if n!='profile.json':
    e=index[n];assert (sha(b),len(b),m.mode)==(e['sha256'],e['size'],e['mode'])
   else:assert b==(ROOT/'r23a/profile.json').read_bytes()
   add('sdk/'+n,b,m.mode if n in SDK_FILES else 0o644,'native' if n.startswith('bin/') else 'raw-sdk' if n.startswith('lib/') else 'documentation',
       dict(commit=PARENT,path=str(archive.relative_to(ROOT)),archive_sha256=sha(archive.read_bytes()),member=n), 'Apache-2.0' if n in SDK_FILES else 'original upstream notice')
 for src,dst in [('PACKAGE-README.md','README.md'),('DEPENDENCIES.md','DEPENDENCIES.md'),('RELEASE-GATES.md','RELEASE-GATES.md')]:
  add(dst,(R/src).read_bytes(),0o644,'documentation',dict(milestone='R28-A',path='r28a/'+src),'CC-BY-4.0')
 rows.sort(key=lambda x:x['path'])
 totals={}
 for e in rows:
  group=totals.setdefault(e['group'],dict(files=0,bytes=0));group['files']+=1;group['bytes']+=e['size']
 manifest=dict(format='PZ-DIST/1',name=NAME,version=VERSION,status='lab release candidate; not production signed',target='Linux x86-64 4 KiB pages',parent_commit=PARENT,files=rows,totals=totals)
 files['MANIFEST.json']=(jsonbytes(manifest),0o644)
 files['SHA256SUMS']=(''.join(f'{sha(b)}  {path}\n' for path,(b,_) in sorted(files.items())).encode(),0o644)
 return files,manifest
def dirs(files):
 out={NAME}
 for path in files:
  p=Path(NAME)/path
  out.update(str(d) for d in p.parents if str(d)!='.')
 return sorted(out)
def tar_bytes(files):
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w',format=tarfile.USTAR_FORMAT) as t:
  for path in dirs(files):
   m=tarfile.TarInfo(path);m.type=tarfile.DIRTYPE;m.mode=0o700 if path==NAME else 0o755;m.mtime=0;t.addfile(m)
  for path,(b,mode) in sorted(files.items()):
   m=tarfile.TarInfo(NAME+'/'+path);m.mode=mode;m.size=len(b);m.mtime=0;t.addfile(m,io.BytesIO(b))
 return buf.getvalue()
def compressed(raw):
 buf=io.BytesIO()
 with gzip.GzipFile(filename='',mode='wb',fileobj=buf,mtime=0,compresslevel=9) as g:g.write(raw)
 return buf.getvalue()
def build():
 files,manifest=make_payload();archive=compressed(tar_bytes(files));summary=dict(version=VERSION,parent_commit=PARENT,archive=ARCHIVE,archive_sha256=sha(archive),archive_bytes=len(archive),manifest_sha256=sha(files['MANIFEST.json'][0]),file_count=len(files),payload_files=len(manifest['files']),installed_file_bytes=sum(len(x[0]) for x in files.values()),totals=manifest['totals'],status=manifest['status'])
 return archive,summary,files
if __name__=='__main__':
 archive,summary,files=build();d=R/'dist';d.mkdir(exist_ok=True)
 (d/ARCHIVE).write_bytes(archive);(d/'release.json').write_bytes(jsonbytes(summary));(d/'SHA256SUMS').write_text(f'{sha(archive)}  {ARCHIVE}\n');print(json.dumps(summary,indent=2))
