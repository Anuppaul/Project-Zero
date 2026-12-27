"""Verified external lab venv. Never installs into or modifies the managed host."""
import argparse,base64,csv,email.parser,hashlib,importlib.metadata as md,io,json,os,pathlib,re,stat,subprocess,sys,venv,zipfile
from packaging.utils import canonicalize_name
ROOT=pathlib.Path(__file__).resolve().parent.parent
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'r28bm'))
import dependency_review as D
CAP=64*1024*1024
CAND={
 'mcp':('1.30.0','mcp-1.30.0-py3-none-any.whl','666edb5009503e1047c9d60346a756f94b261f05cc2625f23d41c728ffc484d0','mcp-release.json','modelcontextprotocol/python-sdk'),
 'pyjwt':('2.15.0','pyjwt-2.15.0-py3-none-any.whl','7a3742debf6b879e912dbb9819ceec1594be812452b78c5f2e2dfc56564954f8','pyjwt-release.json','jpadilla/pyjwt'),
 'certifi':(D.VERSION,D.WHEEL_NAME,D.WHEEL_SHA,None,None)}
require=D.require
def safe(n):
 p=pathlib.PurePosixPath(n)
 require(type(n) is str and len(n)<=400 and not n.startswith('/') and '\\' not in n and all(x not in ('','.','..') and re.fullmatch(r'[A-Za-z0-9_.+@ -]+',x) for x in n.split('/')) and p.as_posix()==n and not n.endswith(('.pth','.pyc','.pyo')) and not any(x.endswith('.data') for x in p.parts),'member path')
 return p
def frozen():
 j=json.loads((ROOT/'r28r/dependency-evidence.json').read_bytes())['optional_mcp']
 require(len(j['packages'])==j['package_count']==29 and len({p['name'] for p in j['packages']})==29,'closure')
 return j['packages']
def wheel(path,name,version,digest):
 raw=D.read_regular(path,CAP);require(D.digest(raw)==digest,'wheel digest')
 files={}
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  members=z.infolist();require(1<=len(members)<=4096 and len({i.filename for i in members})==len(members) and sum(i.file_size for i in members)<=CAP,'archive bound')
  for i in members:
   n=i.filename;typ=(i.external_attr>>16)&0o170000
   require(n==i.orig_filename and not i.flag_bits&1,'archive member')
   if i.is_dir():safe(n.rstrip('/'));require(i.file_size==0 and typ in (0,stat.S_IFDIR),'dir type');continue
   safe(n);require(typ in (0,stat.S_IFREG) and i.compress_type in (0,8),'member type')
   b=z.read(i);require(len(b)==i.file_size,'member size');files[n]=b
 records=[n for n in files if n.endswith('.dist-info/RECORD')];require(len(records)==1,'wheel RECORD')
 r=records[0];dist=r.rsplit('/',1)[0]+'/'
 m=email.parser.BytesParser().parsebytes(files[dist+'METADATA']);w=email.parser.BytesParser().parsebytes(files[dist+'WHEEL'])
 require(canonicalize_name(m['Name'])==name and m['Version']==version and w.get_all('Tag')==['py3-none-any'] and w['Root-Is-Purelib']=='true','wheel identity or tag')
 rows=D.rows(files[r]);require(rows.keys()==files.keys() and rows[r]==('',''),'wheel coverage')
 for n,b in files.items():
  if n!=r:require(rows[n]==(D.record_hash(b),str(len(b))),'wheel RECORD mismatch')
 if name=='certifi':D.wheel_members(raw,D.WHEEL_SHA,D.SOURCE_SHA,D.SOURCE_SIZE)
 return files
def public_pins(name):
 version,filename,digest,metadata,repo=CAND[name]
 j=json.loads(D.read_regular(HERE/metadata,CAP));require(canonicalize_name(j['info']['name'])==name and j['info']['version']==version,'release identity')
 rows=[r for r in j['urls'] if r['filename']==filename]
 require(len(rows)==1 and rows[0]['digests']['sha256']==digest and rows[0]['packagetype']=='bdist_wheel' and not rows[0]['yanked'],'release pin')
 prov=HERE/(filename+'.provenance.json');a=json.loads(D.read_regular(prov,CAP))
 bs=a['attestation_bundles'];require(len(bs)==1 and bs[0]['publisher']['repository']==repo and len(bs[0]['attestations'])==1,'publisher provenance scope')
 return dict(name=name,version=version,wheel=filename,wheel_sha256=digest,wheel_bytes=rows[0]['size'],release_metadata_sha256=D.digest((HERE/metadata).read_bytes()),provenance_sha256=D.digest(prov.read_bytes()),repository=repo)
def read_member(path):
 st=path.lstat()
 if st.st_size:return D.read_regular(path,CAP)
 require(stat.S_ISREG(st.st_mode),'empty file shape')
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  require(D.meta(st)==D.meta(os.fstat(fd)) and os.read(fd,1)==b'' and D.meta(st)==D.meta(os.fstat(fd))==D.meta(path.lstat()),'empty file changed')
  return b''
 finally:os.close(fd)
def managed_files(p):
 name=p['name'];d=md.distribution(name);require(d.version==p['version'],'managed version differs')
 files={};hashed=0;excluded=0
 for f in d.files or []:
  n=str(f)
  if '..' in pathlib.PurePosixPath(n).parts:
   if f.hash:excluded+=1
   continue
  if not f.hash:
   if n.endswith('.dist-info/RECORD'):files[n]=D.read_regular(pathlib.Path(d.locate_file(f)),CAP)
   continue
  safe(n);require(f.hash.mode=='sha256','hash algorithm')
  q=pathlib.Path(d.locate_file(f));b=read_member(q)
  require(D.record_hash(b)=='sha256='+f.hash.value and len(b)==f.size,'managed RECORD mismatch')
  require(n not in files,'duplicate installed path');files[n]=b;hashed+=1
 require(hashed+excluded==p['hashed'] and len([n for n in files if n.endswith('.dist-info/RECORD')])==1,'historical hash count or RECORD')
 return files,hashed,excluded
def emit(site,files,seen):
 for n,b in files.items():
  p=safe(n);require(n not in seen,'package collision');seen.add(n)
  out=site/p;out.parent.mkdir(parents=True,exist_ok=True);require(not out.exists(),'path already exists')
  with out.open('xb') as f:f.write(b)
def main():
 a=argparse.ArgumentParser();a.add_argument('work',type=pathlib.Path);a.add_argument('wheels',type=pathlib.Path);a.add_argument('certifi',type=pathlib.Path);args=a.parse_args()
 work=args.work.resolve();require(not work.exists(),'fresh work required');work.mkdir(mode=0o700)
 env=work/'venv';venv.EnvBuilder(with_pip=False,system_site_packages=False,symlinks=True).create(env)
 py=env/'bin/python';site=env/'lib'/('python%d.%d'%sys.version_info[:2])/'site-packages';require(site.is_dir() and not list(site.iterdir()),'empty isolated site')
 seen=set();rows=[]
 for p in frozen():
  n=p['name']
  if n in CAND:
   v,filename,sha,_,_=CAND[n]
   if n!='certifi':public_pins(n)
   files=wheel(args.certifi if n=='certifi' else args.wheels/filename,n,v,sha)
   rows.append(dict(name=n,version=v,source='PINNED_PUBLISHED_WHEEL',copied_files=len(files),verified_hashed=len(files)-1,excluded_external_hashed=0))
  else:
   files,h,x=managed_files(p);rows.append(dict(name=n,version=p['version'],source='MANAGED_RECORD_MATCHED_COPY',copied_files=len(files),verified_hashed=h,excluded_external_hashed=x))
  emit(site,files,seen)
 os.chmod(work,0o700)
 report=dict(schema='PZDBES-ISOLATED-CANDIDATE-1',packages=rows,package_count=len(rows),copied_file_count=len(seen),copied_hashed_file_count=sum(p['verified_hashed'] for p in rows),excluded_external_hashed_count=sum(p['excluded_external_hashed'] for p in rows),managed_modified=False,certifi_candidate_uses_published_bundle=True,production='NOT_ACCEPTED',dependency_gate='BLOCKED',gate_promoted=False)
 (work/'materialized.json').write_bytes(D.pretty(report));print('materialized',len(rows),'distributions;',len(seen),'files')
if __name__=='__main__':main()
