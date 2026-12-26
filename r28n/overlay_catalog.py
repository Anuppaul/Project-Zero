"""Pinned external archive offsets and unchanged audited R28-K byte components."""
import importlib.util,io,pathlib,sys,tarfile
from verify_package import R,ROOT,DEST,ARCHIVE,validate,sha,K
STAGE='.pz-dbes-host-overlay-stage-1.1.0-lab.1'
RETAINED='.pz-dbes-host-overlay-retained-1.1.0-lab.1'
NAMES=[STAGE,DEST,RETAINED];MAGIC=b'PZHOIR01'
N=28645;D=102400
CHASH='8ae67df476db0e982346e8a19ca3c99a34d637d77d6095fe3880cea60fa0d7b4'
DHASH='aab7f8dec75c9c182f4bdb56fea22f12f276f14f15312384ee354e5778fdaf89'
MHASH='f0633deea210e89ee6f69d08960d51371a060c7a9a4fc642f35729f4e5c41c6d'
def bundle():
 comp=(R/'dist'/ARCHIVE).read_bytes();assert len(comp)==N and sha(comp)==CHASH
 f,ds,_,plain=validate(comp,CHASH,MHASH);assert len(plain)==D and sha(plain)==DHASH
 dirs=['']+sorted(ds,key=lambda n:(n.count('/'),n));files={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   if m.isdir():assert m.mode==ds[m.name]
   else:
    b=plain[m.offset_data:m.offset_data+m.size];assert f[m.name]==(b,m.mode)
    files[m.name]=(m.offset_data,m.size,m.mode,sha(b))
 assert len(dirs)==4 and len(files)==13 and max(v[1] for v in files.values())<0x100000
 return comp,plain,dirs,files
def modes():
 _,ds,_,_=validate((R/'dist'/ARCHIVE).read_bytes(),CHASH,MHASH)
 return {'':0o700,**ds}
def components():
 old=sys.modules.get('verify_package')
 try:
  sys.modules['verify_package']=K
  spec=importlib.util.spec_from_file_location('_frozen_control_catalog',ROOT/'r28k/catalog.py')
  mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 finally:
  if old is None:sys.modules.pop('verify_package',None)
  else:sys.modules['verify_package']=old
 return mod.components()
def sha_body():return components()[1]
def archive_sha_body():
 # This overlay is far below the canonical 1 MiB SHA bound; no cap patch.
 assert max(N,D)<1048576
 return sha_body()
