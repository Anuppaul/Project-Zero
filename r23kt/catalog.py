"""Frozen archive/catalog pins; external data layout and test fixture only."""
import hashlib,io,json,pathlib,tarfile
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
ARCHIVE='r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
PINS={ARCHIVE:(41012,'d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f'),'r23a/profile.json':(10116,'313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f'),'r23b/verify-profile':(4877,'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d')}
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
 b=(ROOT/p).read_bytes();n,d=PINS[p]
 if len(b)!=n or sha(b)!=d:raise ValueError('pin mismatch '+p)
 return b
def catalog():
 archive=pin(ARCHIVE);profile=pin('r23a/profile.json');doc=json.loads(profile);assert doc['profile']=='project-zero-sdk-lab' and doc['version']=='1.0.0'
 expected={x['path']:(x['size'],x['mode'],x['sha256']) for x in doc['entries']};assert len(expected)==30
 expected['profile.json']=(len(profile),0o644,sha(profile));files={}
 with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as t:
  for m in t:
   n=m.name;assert n not in files and n in expected and all(x not in ('','.','..') for x in n.split('/')) and m.type==tarfile.REGTYPE and m.uid==m.gid==m.mtime==0 and not m.linkname
   b=t.extractfile(m).read();assert (len(b),m.mode,sha(b))==expected[n];files[n]=(b,m.mode)
 assert set(files)==set(expected) and files['profile.json'][0]==profile
 dirs={''}
 for n in files:
  for p in pathlib.PurePosixPath(n).parents:dirs.add('' if str(p)=='.' else str(p))
 dirs=sorted(dirs,key=lambda x:(x.count('/') if x else -1,x));assert len(dirs)==7
 return dirs,dict(sorted(files.items()))
def sha_body():
 b=catalog()[1]['lib/sha256.bin'][0];assert len(b)==965 and sha(b)=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000';return b
