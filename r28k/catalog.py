"""External pinned detached archive offset catalog; no generic runtime parser."""
import gzip,hashlib,io,pathlib,sys,tarfile,struct
from verify_package import DEST,ARCHIVE,validate,sha
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
STAGE='.pz-dbes-control-stage-1.1.0-lab.1'
RETAINED='.pz-dbes-control-retained-1.1.0-lab.1'
NAMES=[STAGE,DEST,RETAINED];MAGIC=b'PZCPIR01'
N=478431;D=860160
CHASH='0a6d6d407bd81bce4794ff333b1da00bda9d36dcde712416f771af900cd8d3c7'
DHASH='34577ef0980fe369fcf7b74b2050ee675d50823d8e5e1d6b7cffa3de2e0a142d'
MHASH='f5051e35228122080bdbe66ae4dcc56154d776b3f2d72c2fedfa174e61968c58'
def bundle():
 comp=(R/'dist'/ARCHIVE).read_bytes()
 assert len(comp)==N and sha(comp)==CHASH
 f,ds,_,plain=validate(comp,CHASH,MHASH);assert len(plain)==D and sha(plain)==DHASH
 dirs=['']+sorted(ds,key=lambda n:(n.count('/'),n));files={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   if m.isdir():assert m.mode==ds[m.name]
   else:
    b=plain[m.offset_data:m.offset_data+m.size];assert f[m.name]==(b,m.mode)
    files[m.name]=(m.offset_data,m.size,m.mode,sha(b))
 assert len(dirs)==5 and len(files)==21 and max(v[1] for v in files.values())<0x100000
 return comp,plain,dirs,files
def modes():
 _,ds,_,_=validate((R/'dist'/ARCHIVE).read_bytes(),CHASH,MHASH)
 return {'':0o700,**ds}
def components():
 gun=(ROOT/'r23ke/gunzip-native').read_bytes()
 assert len(gun)==3533 and sha(gun)=='973176f6f8220c64ee235e7bc2798eaaa2c3ddac255a5d0a703ab49a54c28069'
 current=(ROOT/'r28f/dist/project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64.tar.gz').read_bytes()
 assert sha(current)=='b77cff878928e07b3e9765427eac20acdc06162902370d5b5ffdf435307815d5'
 with tarfile.open(fileobj=io.BytesIO(current),mode='r:gz') as t:cat=t.extractfile('sdk/catalogs/catalog.pzc').read()
 assert sha(cat)=='361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105'
 n=struct.unpack_from('<I',cat,12)[0];body=cat[24+56*n:24+56*n+965]
 assert sha(body)=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
 return gun,body
def sha_body():return components()[1]
def archive_sha_body():
 b=bytearray(sha_body());assert b[0x12:0x1f]==bytes.fromhex('4881fe000010000f870b010000');b[0x17]=0x40
 return bytes(b)
