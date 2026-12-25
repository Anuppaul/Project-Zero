"""Deterministic external release inputs, provenance and capabilities."""
import hashlib,importlib.util,io,json,pathlib,tarfile
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
VERSION='1.0.0';NAME='project-zero-sdk-lifecycle-lab';BASENAME=f'{NAME}-{VERSION}-linux-x86_64';ARCHIVE=BASENAME+'.tar.gz'
PARENT='d7c2a0f8d40bad1f2bbe6523baf296f92fab9494'
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(doc):return (json.dumps(doc,sort_keys=True,indent=2,ensure_ascii=True)+'\n').encode()
def pin(path,n,d):
 b=(ROOT/path).read_bytes()
 if len(b)!=n or sha(b)!=d:raise ValueError('pin mismatch '+path)
 return b
def pinned_hash(path,d):
 b=(ROOT/path).read_bytes()
 if sha(b)!=d:raise ValueError('pin mismatch '+path)
 return b
spec=importlib.util.spec_from_file_location('_ko',ROOT/'r23ko/layout.py');KO=importlib.util.module_from_spec(spec);spec.loader.exec_module(KO)
DOCS={'r23ko':'72f2fcb01d247247b6d6d560eca24128a2d88f4ae15ee82f3b9abc99e7288280','r23kd':'be5ab920d2d82796362fb6b6f7dd5d478f7ba17d43a9801c5cc7ea9cc68a1c09','r23kj':'6ab22496186442a4bb4a691aea5856e51fda11fc1c0b77a3175e526776b105c9','r23km':'e4c3e09be8adcccbf965754bea48d7102e0b070682bb2854b6d8eedd9ed892d0','r23kl':'fd371efa21a2db882f4153d0170ac36cd6c0ee12ee36c41827aecd2dd33ed7c1','r23kn':'a9bb89b7823723ec296c89a3490d49ad896dd61fd21fd4e7ae88b6afc43f26e4'}
ARGS={'install':['EXPECTED'],'recover-install':[],'status':[],'recover-state':[],'activate':['EXPECTED','STAGE'],'rollback':['EXPECTED'],'inventory':[],'quarantine':['EXPECTED','STAGE'],'inspect-quarantine':['EXPECTED','STAGE'],'restore':['EXPECTED_CURRENT','RETAINED'],'inspect-restore':['RETAINED']}
READONLY={'status','inventory','inspect-quarantine','inspect-restore'}
def fixture_archive():return pin('r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz',41012,'d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f')
def sha_body():
 with tarfile.open(fileobj=io.BytesIO(fixture_archive())) as t:b=t.extractfile('lib/sha256.bin').read()
 if len(b)!=965 or sha(b)!='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000':raise ValueError('SHA body pin')
 return b
def payload():
 files={}
 def add(name,b,mode,source):files[name]=(b,mode,source)
 add('bin/sdk-native',pin('r23ko/sdk-native',312559,'650c73597db9823d964e6c5138ce5c96e5bb3c3730385341110e590314ae43e2'),0o755,'r23ko/sdk-native@'+PARENT)
 for k,d in DOCS.items():add('docs/'+k+'/ABI.md',pinned_hash(k+'/ABI.md',d),0o644,k+'/ABI.md@'+PARENT)
 add('README.md',(R/'KIT-README.md').read_bytes(),0o644,'r23kp/KIT-README.md')
 add('LICENSE',pinned_hash('r23kp/inputs/LICENSE','cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30'),0o644,'repository LICENSE@'+PARENT)
 add('NOTICE',pinned_hash('r23kp/inputs/NOTICE','99d500520ff4d695c00d1fb81c19d0cf011ab62cd0b15dc5e0044226803414d4'),0o644,'repository NOTICE@'+PARENT)
 with tarfile.open(fileobj=io.BytesIO(fixture_archive())) as t:
  for n in ('licenses/README.md','licenses/CC-BY-4.0.txt'):add(n,t.extractfile(n).read(),0o644,'frozen R23-A archive:'+n)
 spec=importlib.util.spec_from_file_location('_oracle',ROOT/'r23d/oracle.py');oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
 record=oracle.packet()
 if len(record)!=59326 or sha(record)!='02a568c4761a3261a72f386b2c2c678f1c4fe2d849e9f396e666008422bd393b' or not oracle.check(record):raise ValueError('existing lab record pin')
 add('fixtures/r23a-lab-release.pzsdk',record,0o644,'r23d/oracle.py deterministic public lab record')
 for k,p in KO.PINS.items():pin(*p)
 return files
def entries(files):
 return [dict(path=n,size=len(b),mode=f'{m:04o}',sha256=sha(b),source=s) for n,(b,m,s) in sorted(files.items())]
def catalog():
 files=payload()
 manifest={'schema':'PZ-SDK-LIFECYCLE-KIT-1','name':NAME,'version':VERSION,'source_commit':PARENT,'source_commit_scope':'published upstream component/ABI parent, new kit artifacts built by R23-K-P','status':'laboratory-only',
 'platform':{'os':'Linux','arch':'x86_64','elf':'static ELF64','native_runtime_dependencies':[],'kernel_features':['close_range','memfd_create executable sealing mask 0x3f','execveat AT_EMPTY_PATH','openat2','renameat2 RENAME_NOREPLACE','pidfd','timerfd','flock','fsync','getrandom'],'physical_ubuntu_26_04':'not tested in this milestone'},
 'authority':'FD3 owned 0700 stable private parent; stdin/stdout/stderr open; distinct kit and lifecycle directories',
 'components':[dict(id=k,path=p[0],size=p[1],sha256=p[2]) for k,p in KO.PINS.items()],
 'commands':[dict(command=c,args=ARGS[c],argc=n,component=k,read_only=c in READONLY,stdin='public lab signed record' if c=='install' else 'ignored') for c,n,k,_ in KO.COMMANDS],
 'inventory_abi':'PZKM002','lab_fixture':{'format':'PZSDK001','profile_version':'1.0.0','trust':'public laboratory test key, not production'},
 'entries':entries(files),'installed_verifier':{'path':'bin/verify-kit','algorithm':'pinned native scalar SHA-256','self_bytes':'excluded from recursive installed hash check; external archive and release descriptor cover verifier','manifest_bytes':'included by verifier; external descriptor covers manifest'},
 'release_integrity':'external trusted archive SHA-256; not a production signature',
 'limitations':['fixed frozen R23-A profile','trusted stable namespace','no production signing','no physical power-loss acceptance','no full DBES or OS acceptance']}
 files['manifest.json']=(canonical(manifest),0o644,'generated canonical capability/provenance manifest')
 return files
def directories(files):
 dirs={''}
 for n in files:
  p=pathlib.PurePosixPath(n)
  for parent in p.parents:dirs.add('' if str(parent)=='.' else str(parent))
 return sorted(dirs,key=lambda x:(x.count('/') if x else -1,x))
