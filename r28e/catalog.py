"""RC2 exact pinned layout; external verification only."""
import gzip,hashlib,io,pathlib,tarfile,importlib.util
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
def load(path,name):
 s=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
A=load('r28b/catalog.py','_rc1')
DEST='project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64';STAGE='.pz-dbes-stage-1.0.0-rc.2-lab';RETAINED='.pz-dbes-retained-1.0.0-rc.2-lab'
NAMES=[STAGE,DEST,RETAINED];MAGIC=b'PZDBI01\0'
N=112853;D=604160;CHASH='1362c6ee85e27506fa15da373470dffd3a466d175774afddea5bd4476a26eb64';DHASH='eded7401ba5a3904c5de6caf9af4c70049651afa5381db9bd3025c9552ca9312'
def sha(b):return hashlib.sha256(b).hexdigest()
def bundle():
 comp=(R/'dist'/(DEST+'.tar.gz')).read_bytes();assert len(comp)==N and sha(comp)==CHASH
 plain=gzip.decompress(comp);assert len(plain)==D and sha(plain)==DHASH
 f,ds,_=load('r28e/verify_release.py','_rc2_v').check_archive(comp,CHASH)
 dirs=[];files={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   p=m.name[len(DEST):].lstrip('/')
   if m.isdir():dirs.append(p);assert m.mode==(0o755 if p else 0o700)
   else:
    b=plain[m.offset_data:m.offset_data+m.size];assert f[p]==(b,m.mode);files[p]=(m.offset_data,m.size,m.mode,sha(b))
 assert len(dirs)==29 and len(files)==91 and dirs[0]=='' and len(ds)==len(dirs)
 return comp,plain,dirs,files
def components():return A.components()
def sha_body():return A.sha_body()
