"""External pinned canonical offset layout for R28-F only."""
import gzip,hashlib,io,pathlib,sys,tarfile,struct
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28f'))
from verify_release import validate
DEST='project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64'
STAGE='.pz-dbes-stage-1.1.0-rc.1-lab'
RETAINED='.pz-dbes-retained-1.1.0-rc.1-lab'
NAMES=[STAGE,DEST,RETAINED];MAGIC=b'PZDBI02\0'
N=222799;D=1310720
CHASH='b77cff878928e07b3e9765427eac20acdc06162902370d5b5ffdf435307815d5'
DHASH='ed1a932c29dd6a8ded1da5bd381fb9096638531bfb5ce702b9fecc903fefeb9e'
MHASH='f91d7dd9f626b4c4a373912fc2aa86c127e8e5ba5e927f52e44e1a37d6076739'
def sha(b):return hashlib.sha256(b).hexdigest()
def bundle():
 comp=(ROOT/'r28f/dist'/(DEST+'.tar.gz')).read_bytes()
 assert len(comp)==N and sha(comp)==CHASH
 plain=gzip.decompress(comp);assert len(plain)==D and sha(plain)==DHASH
 f,ds,_=validate(comp,CHASH,MHASH)
 dirs=['']+sorted(ds,key=lambda n:(n.count('/'),n));files={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   if m.isdir():assert m.mode==ds[m.name]
   else:
    b=plain[m.offset_data:m.offset_data+m.size];assert f[m.name]==(b,m.mode)
    files[m.name]=(m.offset_data,m.size,m.mode,sha(b))
 assert len(dirs)==42 and len(files)==164 and max(v[1] for v in files.values())<65536
 return comp,plain,dirs,files
def modes():
 comp=(ROOT/'r28f/dist'/(DEST+'.tar.gz')).read_bytes()
 _,ds,_=validate(comp,CHASH,MHASH);return {'':0o700,**ds}
def components():
 gun=(ROOT/'r23ke/gunzip-native').read_bytes()
 assert len(gun)==3533 and sha(gun)=='973176f6f8220c64ee235e7bc2798eaaa2c3ddac255a5d0a703ab49a54c28069'
 comp=(ROOT/'r28f/dist'/(DEST+'.tar.gz')).read_bytes();f,_,_=validate(comp,CHASH,MHASH)
 cat=f['sdk/catalogs/catalog.pzc'][0];n=struct.unpack_from('<I',cat,12)[0]
 body=cat[24+56*n:24+56*n+965]
 assert sha(body)=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
 return gun,body
def sha_body():return components()[1]
def archive_sha_body():
 # Private decoder-admission derivative only: widen the pinned 1 MiB cap
 # to 4 MiB. No other byte changes; canonical SDK component stays frozen.
 b=bytearray(sha_body());assert b[0x12:0x1f]==bytes.fromhex('4881fe000010000f870b010000')
 b[0x17]=0x40
 return bytes(b)

