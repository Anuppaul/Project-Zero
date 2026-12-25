"""External exact candidate layout; no runtime parsing or code compilation."""
import gzip, hashlib, io, pathlib, tarfile, importlib.util
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
DEST='project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64'
STAGE='.pz-dbes-stage-1.0.0-rc.1-lab';RETAINED='.pz-dbes-retained-1.0.0-rc.1-lab'
NAMES=[STAGE,DEST,RETAINED];MAGIC=b'PZDBI01\0'
N=119996;D=604160
CHASH='b177b1d65740dc0484c9ea20365aef4bc59a250efc82c23636d6779f176e414f'
DHASH='3835ab2c65683bbc70c5b6d4280e6f161a0a51cacf30627bdab888aecc30a008'
def load(path,name):
 s=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(b):return hashlib.sha256(b).hexdigest()
def bundle():
 comp=(ROOT/'r28a/dist'/(DEST+'.tar.gz')).read_bytes()
 assert len(comp)==N and sha(comp)==CHASH
 plain=gzip.decompress(comp);assert len(plain)==D and sha(plain)==DHASH
 expected,ds,_=load('r28a/verify_release.py','r28a_verify').check_archive(comp,CHASH)
 dirs=[];files={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   p=m.name[len(DEST):].lstrip('/')
   if m.isdir():dirs.append(p);assert m.mode==(0o755 if p else 0o700)
   else:
    b=plain[m.offset_data:m.offset_data+m.size];assert expected[p]==(b,m.mode)
    files[p]=(m.offset_data,m.size,m.mode,sha(b))
 assert len(dirs)==28 and len(files)==89 and dirs[0]=='' and len(ds)==len(dirs)
 return comp,plain,dirs,files
def components():
 gun,_,sha=load('r23kq/catalog.py','r23kq_catalog').components()
 return gun,sha
def sha_body():return components()[1]
