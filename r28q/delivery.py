"""External release assembly/validation only; no runtime or candidate execution."""
import argparse,hashlib,importlib.util,json,os,pathlib,stat,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
SOURCE_COMMIT='d15e40ffe2acf9b4a9a4bea4b916108813ec8e8c'
spec=importlib.util.spec_from_file_location('_launch_kit',ROOT/'r28p/verify_package.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P);N=P.N;K=P.K
sha=P.sha;dump=P.dump;need=P.need
PINS=json.loads((R/'SOURCE-PINS.json').read_bytes())
PLANES={'control':('dbes-control',P.COMPAT['control_archive'],P.COMPAT['control_archive_sha256'],P.COMPAT['control_manifest_sha256'],P.CONTROL_BHASH),
 'overlay':('dbes-host-overlay',P.OVERLAY_ARCHIVE,P.OVERLAY_CHASH,P.OVERLAY_MHASH,P.OVERLAY_BHASH),
 'launch':('dbes-host-launch-kit',P.ARCHIVE,'7d15c01deb9a95c8df280066e1f444ff45fcd267933eba75e0864bed06f94501','5edeccf11350293b1f2dc33422b4fd4392427f74970b6a2e4a565ab3f08f0649','63d0f69122fd38233b865a4e716103ee222e051a13f276f18bada252b45dcf6f')}
MANIFEST='DELIVERY.json'
def metadata():
 return {'format':'PZDBES-FLAT-DELIVERY-1','status':'digest-pinned-public-lab-only','version':'1.1.0-lab.1','target':'Linux x86-64 SysV 4 KiB','source_commit':SOURCE_COMMIT,'root_mode':0o700,
  'files':[{'path':n,**e} for n,e in sorted(PINS.items())],
  'planes':{n:{'archive':a,'archive_sha256':h,'manifest_sha256':m,'bootstrap_sha256':b,'deploy':prefix+'-deploy','recovery':prefix+'-recovery'} for n,(prefix,a,h,m,b) in PLANES.items()},
  'compatibility':P.COMPAT,'atomicity':'one native plane operation per invocation; no cross-plane transaction'}
def catalog():
 return {**PINS,MANIFEST:{'mode':0o644,'size':len(dump(metadata())),'sha256':sha(dump(metadata()))}}
def crosscheck(files):
 need(set(files)==set(catalog()),'exact delivery set')
 for n,e in catalog().items():need(len(files[n])==e['size'] and sha(files[n])==e['sha256'],'exact source pin '+n)
 need(files[MANIFEST]==dump(metadata()),'exact delivery manifest')
 for n,(prefix,a,h,m,b) in PLANES.items():
  boot=files[n+'-BOOTSTRAP.json'];man=files[n+'-MANIFEST.json'];need(sha(boot)==b and sha(man)==m and sha(files[a])==h,'upstream identities '+n)
  obj=json.loads(boot);need(dump(obj)==boot and obj['archive']==a and obj['archive_sha256']==h and obj['manifest_sha256']==m,'bootstrap chain '+n)
  need([e['path'] for e in obj['native_bootstrap']]==[prefix+'-deploy',prefix+'-recovery'],'bootstrap inventory '+n)
  for e in obj['native_bootstrap']:
   q=e['path'];need((e['size'],e['sha256'],e['mode'])==(len(files[q]),sha(files[q]),PINS[q]['mode']) and files[q][:7]==b'\x7fELF\x02\x01\x01','bootstrap ELF '+q)
 of,cf=P.verify_upstream(files[PLANES['overlay'][1]],files[PLANES['control'][1]])
 kit,_,_,_=P.validate(files[PLANES['launch'][1]],PLANES['launch'][2],PLANES['launch'][3])
 for tag,up in [('overlay','R28-N'),('control','R28-K')]:
  for kind in ('BOOTSTRAP','MANIFEST'):need(kit[f'trust/{up}-{kind}.json'][0]==files[f'{tag}-{kind}.json'],'kit upstream record linkage')
 return of,cf,kit
def sources():
 f={n:(ROOT/e['source']).read_bytes() for n,e in PINS.items()};f[MANIFEST]=dump(metadata());crosscheck(f);return f
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def verify(root):
 mode=stat.S_IMODE;root=pathlib.Path(root)
 flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
 fd=os.open(root,flags)
 try:
  st=os.fstat(fd);need(st.st_uid==os.geteuid() and mode(st.st_mode)==0o700,'private release root')
  need(set(os.listdir(fd))==set(catalog()),'release root inventory')
  f={}
  for n,e in catalog().items():
   a=os.stat(n,dir_fd=fd,follow_symlinks=False);need(stat.S_ISREG(a.st_mode) and a.st_uid==os.geteuid() and a.st_nlink==1 and mode(a.st_mode)==e['mode'] and a.st_size==e['size'],'member metadata '+n)
   in_fd=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
   try:
    need(stamp(os.fstat(in_fd))==stamp(a),'member identity '+n);b=os.pread(in_fd,e['size']+1,0);need(stamp(os.fstat(in_fd))==stamp(a) and stamp(os.stat(n,dir_fd=fd,follow_symlinks=False))==stamp(a),'member stability '+n);f[n]=b
   finally:os.close(in_fd)
  need(set(os.listdir(fd))==set(catalog()) and stamp(os.fstat(fd))==stamp(st),'release root inventory recheck')
  crosscheck(f);return f
 finally:os.close(fd)
def assemble(root):
 f=sources();root=pathlib.Path(root);root.mkdir(mode=0o700);root.chmod(0o700)
 for n,e in catalog().items():
  p=root/n
  with p.open('xb') as out:out.write(f[n]);os.fchmod(out.fileno(),e['mode'])
 verify(root)
def main():
 a=argparse.ArgumentParser();a.add_argument('action',choices=('assemble','verify','manifest'));a.add_argument('path',type=pathlib.Path);v=a.parse_args()
 try:
  if v.action=='assemble':assemble(v.path)
  elif v.action=='verify':verify(v.path)
  else:
   sources()
   with v.path.open('xb') as f:f.write(dump(metadata()))
 except (OSError,ValueError,KeyError,TypeError,EOFError) as e:a.exit(1,'refused: '+str(e)+'\n')
 print(v.action, len(catalog()),'exact flat delivery files')
if __name__=='__main__':main()
