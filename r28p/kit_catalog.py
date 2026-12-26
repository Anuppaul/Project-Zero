"""Pinned external archive offsets and unchanged audited R28-K byte components."""
import importlib.util,io,pathlib,sys,tarfile
from verify_package import R,ROOT,DEST,ARCHIVE,validate,sha,K
STAGE='.pz-dbes-host-launch-kit-stage-1.1.0-lab.1'
RETAINED='.pz-dbes-host-launch-kit-retained-1.1.0-lab.1'
NAMES=[STAGE,DEST,RETAINED];MAGIC=b'PZHLIR01'
N=20397;D=71680
CHASH='7d15c01deb9a95c8df280066e1f444ff45fcd267933eba75e0864bed06f94501'
DHASH='1c18f21e6dc0e126869d4a2d2c8171a6c76b7a76b47b0ab600fd590ad22953d6'
MHASH='5edeccf11350293b1f2dc33422b4fd4392427f74970b6a2e4a565ab3f08f0649'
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
