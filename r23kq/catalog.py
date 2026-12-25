"""Exact frozen KP release inputs; external canonical USTAR offset layout only."""
import gzip,hashlib,io,json,pathlib,tarfile
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
DEST='project-zero-sdk-lifecycle-lab-1.0.0-linux-x86_64';STAGE='.pz-kq-stage-1.0.0'
ARCHIVE=DEST+'.tar.gz';N=146441;D=471040
CHASH='455838925bbe7f7b96d13e8ac15a618f622cc38992ce284ec20db4e358542dbc'
DHASH='af80ae4bff6ede6233be7ce88ddedfb157c67799d0b1e5c631b18f14bcebe543'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path,n,d):
 b=(ROOT/path).read_bytes()
 if len(b)!=n or sha(b)!=d:raise ValueError('pin mismatch '+path)
 return b
def bundle():
 comp=pin('r23kp/dist/'+ARCHIVE,N,CHASH);plain=gzip.decompress(comp)
 assert len(plain)==D and sha(plain)==DHASH
 desc=json.loads((ROOT/'r23kp/dist/release.json').read_bytes());assert desc['archive']==dict(name=ARCHIVE,bytes=N,sha256=CHASH,ustar_bytes=D,ustar_sha256=DHASH)
 dirs=[];files={}
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   assert m.name==DEST or m.name.startswith(DEST+'/')
   name=m.name[len(DEST):].lstrip('/');assert name not in dirs and name not in files and all(s not in ('.','..','') for s in name.split('/')) if name else m.isdir()
   assert m.uid==m.gid==m.mtime==0 and not m.uname and not m.gname and not m.linkname
   if m.isdir():assert m.mode==0o700;dirs.append(name)
   else:
    assert m.type==tarfile.REGTYPE and m.mode in (0o644,0o755)
    b=t.extractfile(m).read();assert b==plain[m.offset_data:m.offset_data+m.size]
    files[name]=(m.offset_data,m.size,m.mode,sha(b))
 assert len(dirs)==11 and len(files)==15 and dirs[0]==''
 assert {n:(sz,mode,hash_) for n,(off,sz,mode,hash_) in files.items()}=={x['path']:(x['size'],int(x['mode'],8),x['sha256']) for x in desc['members']}
 assert {d or '.' for d in dirs}=={d['path'] for d in desc['directories']}
 return comp,plain,dirs,files
def components():
 gunzip=pin('r23ke/gunzip-native',3533,'973176f6f8220c64ee235e7bc2798eaaa2c3ddac255a5d0a703ab49a54c28069')
 verifier=pin('r23kp/verify-kit',6526,'8984f6f067433a0fbe71ee2314a741f6745a1c39118c1e5453f400a62f619e97')
 import tarfile
 with tarfile.open(fileobj=io.BytesIO(pin('r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz',41012,'d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f'))) as t:b=t.extractfile('lib/sha256.bin').read()
 assert len(b)==965 and sha(b)=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
 return gunzip,verifier,b
