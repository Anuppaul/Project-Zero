"""External strict launch-kit verifier and upstream compatibility cross-check.
No execution or extraction of candidate members.
"""
import argparse,ast,gzip,hashlib,importlib.util,io,json,pathlib,re,struct,tarfile,zlib
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('_overlay_verifier',ROOT/'r28n/verify_package.py')
N=importlib.util.module_from_spec(spec);spec.loader.exec_module(N);K=N.K
VERSION='1.1.0-lab.1'
DEST='project-zero-dbes-host-launch-kit-'+VERSION+'-linux-x86_64'
ARCHIVE=DEST+'.tar.gz'
SOURCE_COMMIT='f895e94e82b8e89f827335556cfc8de8c9c7fe89'
CAP=1024*1024
OVERLAY_ARCHIVE=N.ARCHIVE
OVERLAY_CHASH='8ae67df476db0e982346e8a19ca3c99a34d637d77d6095fe3880cea60fa0d7b4'
OVERLAY_MHASH='f0633deea210e89ee6f69d08960d51371a060c7a9a4fc642f35729f4e5c41c6d'
OVERLAY_BHASH='485094b148fc7d848aad016212fb71d387267f09cfc29ba308370d48283f4ca3'
CONTROL_BHASH='c5567360cff530ed4fe87f8917ea44d64e3ad757d809a66c67e9f62905c8e55c'
ADMITTER_PIN='26d457e7ef26b4c8ba85a803f69f1e8e2eeefac4928f72b3870346d91c84cc78'
LAUNCHER_PIN='b1fd0532e9f48b27c8d0c7dc7450d1c54070f08a28edfbc7a1b98a3ea7a35d08'
SNAPSHOT_PIN='a79a8ea368f335d164db21fbca48408173c102978e9b1650776000021afaa23e'
SOURCES_PINS=(('transport',1574,'ab966d635e388827c82770cdedca10022a5192ab0d9f6a114ca2f5d71b3780c9'),
 ('host_gate',6036,'da80eac0d9c7807fabe30df16ad62bbb29f0e30d1eeca5d341cffa98356a5b78'),
 ('author',19111,'5ca599cb57f7e282467d14aae956355b2a8f8f7f229ada6914e176a4c3cf15df'),
 ('server',3183,'46356a668719abd9f65572c1fe88ee8271685afe1c6674c3916a515ea08be1ad'))
COMPAT={**N.COMPAT,'overlay_archive':OVERLAY_ARCHIVE,'overlay_archive_sha256':OVERLAY_CHASH,'overlay_manifest_sha256':OVERLAY_MHASH,
 'overlay_bootstrap_record_sha256':OVERLAY_BHASH,'control_bootstrap_record_sha256':CONTROL_BHASH,
 'source_admitter_bytes':10216,'source_admitter_sha256':ADMITTER_PIN,'optional_launcher_sha256':LAUNCHER_PIN,
 'source_snapshot_magic':'PZHOSR01','source_snapshot_bytes':30144,'source_snapshot_sha256':SNAPSHOT_PIN,
 'optional_host_procfs_anchor_required':True}
SOURCES={
 'launch/host_launch.py':'r28o/host_launch.py','launch/dbes-host-overlay-admit':'r28o/dbes-host-overlay-admit',
 'launch/requirements.txt':'r28m/requirements.txt','docs/R28-O-ABI.md':'r28o/ABI.md',
 'docs/R28-O-DEPENDENCIES.md':'r28o/DEPENDENCIES.md','trust/R28-N-BOOTSTRAP.json':'r28n/dist/BOOTSTRAP.json',
 'trust/R28-N-MANIFEST.json':'r28n/dist/MANIFEST.json','trust/R28-K-BOOTSTRAP.json':'r28k/dist/BOOTSTRAP.json',
 'trust/R28-K-MANIFEST.json':'r28k/dist/MANIFEST.json','README.md':'r28p/PACKAGE.md',
 'LICENSE':'r28k/dist/'+COMPAT['control_archive']+'!LICENSE',
 'NOTICE':'r28k/dist/'+COMPAT['control_archive']+'!NOTICE'}
EXPECTED=set(SOURCES)|{'MANIFEST.json'}
DIRS={'docs':0o700,'launch':0o700,'trust':0o700}
EXE='launch/dbes-host-overlay-admit'
sha=N.sha;need=N.need;dump=N.dump;tar_bytes=N.tar_bytes;compress=N.compress
def mode(n):return 0o755 if n==EXE else 0o644
def kind(n):return 'native-elf' if n==EXE else 'optional-host-python' if n.endswith('.py') else 'upstream-trust-record' if n.startswith('trust/') else 'documentation-or-dependency'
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
 return dict(format='PZDBES-HOST-LAUNCH-KIT-1',version=VERSION,status='digest-pinned-public-lab-only',target='Linux x86-64 SysV 4 KiB',root_mode=0o700,
  source_commit=SOURCE_COMMIT,compatibility=COMPAT,directories=[dict(path=n,mode=m) for n,m in sorted(DIRS.items())],
  files=[dict(path=n,size=len(files[n][0]),mode=mode(n),sha256=sha(files[n][0]),kind=kind(n),source=SOURCES[n]) for n in sorted(SOURCES)])
def launcher_constants(source):
 # Independently parse literal assignments only. Never import/execute launcher.
 parsed=ast.parse(source);wanted={'GATE_PIN','GATE_SIZE','MANIFEST','DISPATCHER','PINS','DEST'};found={}
 for node in parsed.body:
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in wanted:
   name=node.targets[0].id;need(name not in found,'duplicate launcher constant');found[name]=ast.literal_eval(node.value)
 need(set(found)==wanted,'launcher constants');return found
def check_chain(files):
 """Exact independent linked compatibility validation; all fields from pinned records."""
 def record(name,pin):
  b=files['trust/'+name+'.json'][0];need(sha(b)==pin,'upstream record pin '+name)
  obj=json.loads(b);need(dump(obj)==b,'upstream record canonical '+name);return obj
 ov=record('R28-N-MANIFEST',OVERLAY_MHASH);ob=record('R28-N-BOOTSTRAP',OVERLAY_BHASH)
 cm=record('R28-K-MANIFEST',COMPAT['control_manifest_sha256']);cb=record('R28-K-BOOTSTRAP',CONTROL_BHASH)
 need(ov['format']=='PZDBES-HOST-OVERLAY-1' and ov['compatibility']==N.COMPAT,'overlay contract')
 need(ob['format']=='PZDBES-HOST-OVERLAY-BOOTSTRAP-1' and ob['archive']==OVERLAY_ARCHIVE and ob['archive_sha256']==OVERLAY_CHASH and ob['manifest_sha256']==OVERLAY_MHASH and ob['compatibility']==N.COMPAT,'overlay bootstrap link')
 need(cm['format']=='PZDBES-CONTROL-1' and cm['payloads'][next(n for n in cm['payloads'] if '1.1.0' in n)]==COMPAT['active_archive_sha256'],'control payload link')
 need(cb['format']=='PZDBES-CONTROL-BOOTSTRAP-1' and cb['archive']==COMPAT['control_archive'] and cb['archive_sha256']==COMPAT['control_archive_sha256'] and cb['manifest_sha256']==COMPAT['control_manifest_sha256'],'control bootstrap link')
 for record_,names in ((ob,('dbes-host-overlay-deploy','dbes-host-overlay-recovery')),(cb,('dbes-control-deploy','dbes-control-recovery'))):
  need(record_['status']=='digest-pinned-public-lab-only' and [e['path'] for e in record_['native_bootstrap']]==list(names),'bootstrap inventory')
  for e in record_['native_bootstrap']:need(e['mode']==0o755 and e['size']>0 and re.fullmatch('[0-9a-f]{64}',e['sha256']) and re.fullmatch('[0-9a-f]{64}',e['hex_sha256']),'bootstrap identity framing')
 of={e['path']:e for e in ov['files']}
 need(of['r28l/dbes-control-run']['sha256']==COMPAT['dispatcher_sha256'] and of['r28l/dbes-control-run']['size']==COMPAT['dispatcher_bytes'],'dispatcher overlay link')
 for n,size,pin in SOURCES_PINS:
  e=of['host/'+n+'.py'];need((e['size'],e['sha256'])==(size,pin),'source overlay link')
 b=files[EXE][0];need(len(b)==10216 and sha(b)==ADMITTER_PIN and b[:7]==b'\x7fELF\x02\x01\x01','admitter identity')
 launcher=files['launch/host_launch.py'][0];need(sha(launcher)==LAUNCHER_PIN,'launcher identity')
 need(launcher_constants(launcher)=={'GATE_PIN':ADMITTER_PIN,'GATE_SIZE':10216,'MANIFEST':OVERLAY_MHASH,'DISPATCHER':COMPAT['dispatcher_sha256'],'PINS':SOURCES_PINS,'DEST':N.DEST},'launcher fixed compatibility')
 need(files['launch/requirements.txt'][0]==(COMPAT['mcp_optional']+'\n').encode(),'optional dependency')
def verify_upstream(overlay,control):
 """Independent strict archive chain from actual supplied upstream archives."""
 of,_,om,_=N.validate(overlay,OVERLAY_CHASH,OVERLAY_MHASH)
 cf,_,cm,_=K.validate(control,COMPAT['control_archive_sha256'],COMPAT['control_manifest_sha256'])
 header=struct.pack('<8sII32s32s',b'PZHOSR01',4,29904,bytes.fromhex(OVERLAY_MHASH),bytes.fromhex(COMPAT['dispatcher_sha256']))+b''.join(struct.pack('<II32s',i+1,size,bytes.fromhex(pin)) for i,(_,size,pin) in enumerate(SOURCES_PINS))
 snapshot=header+b''.join(of['host/'+n+'.py'][0] for n,_,_ in SOURCES_PINS)
 need(len(snapshot)==30144 and sha(snapshot)==SNAPSHOT_PIN,'actual upstream source snapshot')
 need(cm['payloads'][next(n for n in cm['payloads'] if '1.1.0' in n)]==COMPAT['active_archive_sha256'],'active payload exact pin')
 return of,cf
def validate(raw,archive_pin,manifest_pin):
 need(type(archive_pin) is str and re.fullmatch('[0-9a-f]{64}',archive_pin) and type(manifest_pin) is str and re.fullmatch('[0-9a-f]{64}',manifest_pin),'pin syntax')
 need(len(raw)<=CAP and sha(raw)==archive_pin,'archive identity')
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:plain=gz.read(CAP+1)
 need(len(plain)<=CAP and compress(plain)==raw,'expanded bound/canonical gzip')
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
 need(set(files)==EXPECTED and dirs==DIRS and tar_bytes(files,dirs)==plain,'inventory/canonical USTAR')
 mb=files['MANIFEST.json'][0];need(sha(mb)==manifest_pin and mb==dump(manifest(files)),'manifest exact identity/schema')
 expected=pins()
 for n in SOURCES:need(sha(files[n][0])==expected[n],'frozen source pin '+n)
 check_chain(files)
 return files,dirs,json.loads(mb),plain
def verify_installed(files,dirs,root):K.verify_installed(files,dirs,root)
def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=pathlib.Path);p.add_argument('--archive-sha',required=True);p.add_argument('--manifest-sha',required=True);p.add_argument('--installed',type=pathlib.Path);p.add_argument('--overlay-archive',type=pathlib.Path);p.add_argument('--control-archive',type=pathlib.Path);a=p.parse_args()
 try:
  need((a.overlay_archive is None)==(a.control_archive is None),'both upstream archives required together')
  with a.archive.open('rb') as f:raw=f.read(CAP+1)
  files,dirs,m,_=validate(raw,a.archive_sha,a.manifest_sha)
  if a.installed:verify_installed(files,dirs,a.installed)
  if a.overlay_archive:
   with a.overlay_archive.open('rb') as f:overlay=f.read(CAP+1)
   with a.control_archive.open('rb') as f:control=f.read(K.CAP+1)
   verify_upstream(overlay,control)
 except (OSError,ValueError,TypeError,KeyError,EOFError,tarfile.TarError,zlib.error,SyntaxError,StopIteration) as e:p.exit(1,'refused: '+str(e)+'\n')
 print(f'verified detached host-launch kit {m["version"]}: {len(files)} files / {len(dirs)+1} directories; no execution')
if __name__=='__main__':main()
