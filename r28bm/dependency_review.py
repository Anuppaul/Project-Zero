"""External, read-only certifi evidence comparison. No install or network."""
import argparse,base64,csv,email.parser,hashlib,importlib.metadata as md,io,json,os,pathlib,re,stat,sys,zipfile
VERSION='2026.10.19'
UPSTREAM='662df63d7906df66f1f07c0751a3dfe9da14d914'
SOURCE_SHA='50f79f98dac192b20dbf73f35c56f0b0c557ab267ff5199d1117cc1180b70785'
SOURCE_SIZE=238856
WHEEL_SHA='42d35340cc5b9ba78e818ddbff0c5b1c2b779de448a340fd1b989f5fa8670e1b'
WHEEL_NAME='certifi-2026.10.19-py3-none-any.whl'
ROOT=pathlib.Path(__file__).resolve().parent.parent
SCHEMA='PZDBES-DEPENDENCY-SOURCE-REVIEW-1'
CAP=2*1024*1024
CERT='certifi/cacert.pem'
DIST='certifi-'+VERSION+'.dist-info/'
def require(ok,msg):
 if not ok:raise ValueError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def pretty(o):return (json.dumps(o,indent=2,sort_keys=True)+'\n').encode()
def record_hash(b):return 'sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b'=').decode('ascii')
def meta(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read_regular(path,cap):
 before=path.lstat();require(stat.S_ISREG(before.st_mode) and 0<before.st_size<=cap,'file shape')
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  require(meta(os.fstat(fd))==meta(before),'file changed')
  data=bytearray()
  while len(data)<=cap:
   b=os.read(fd,min(65536,cap+1-len(data)))
   if not b:break
   data.extend(b)
  require(len(data)==before.st_size and meta(os.fstat(fd))==meta(before)==meta(path.lstat()),'file changed')
  return bytes(data)
 finally:os.close(fd)
def base():
 return dict(schema=SCHEMA,version=VERSION,upstream_commit=UPSTREAM,production='NOT_ACCEPTED',dependency_gate='BLOCKED',gate_promoted=False,project_complete=False,installation_authorization_verified=False)
def rows(raw):
 result={}
 for row in csv.reader(io.StringIO(raw.decode('utf-8'),newline=''),strict=True):
  require(len(row)==3 and row[0] not in result,'RECORD shape')
  result[row[0]]=tuple(row[1:])
 return result
def source(path):
 b=read_regular(path,CAP);require(len(b)==SOURCE_SIZE and digest(b)==SOURCE_SHA,'upstream CA digest mismatch')
 return dict(base(),scope='UPSTREAM_SOURCE_CONTENT_MATCH',source_bytes=len(b),source_sha256=digest(b),matches_historical_record=True,independent_wheel_verified=False)
def installed():
 d=md.distribution('certifi');require(d.version==VERSION,'different installed version')
 observed=rows(d.read_text('RECORD').encode('utf-8'));require(CERT in observed,'installed RECORD member missing')
 h,n=observed[CERT];require(h.startswith('sha256='),'installed RECORD digest algorithm')
 b=base64.urlsafe_b64decode(h[7:]+'=');require(len(b)==32 and h=='sha256='+base64.urlsafe_b64encode(b).decode('ascii').rstrip('=') and n.isascii() and n.isdecimal(),'installed RECORD value')
 p=pathlib.Path(d.locate_file(CERT));before=p.lstat();resolved=p.resolve(strict=True);actual=read_regular(resolved,CAP)
 require(meta(p.lstat())==meta(before) and p.resolve(strict=True)==resolved,'installed link changed')
 system=pathlib.Path('/etc/ssl/certs/ca-certificates.crt').resolve(strict=True);sysdata=read_regular(system,CAP)
 ps=resolved.stat();ss=system.stat()
 return dict(base(),scope='INSTALLED_OBSERVATION_ONLY',record_sha256=b.hex(),record_bytes=int(n),record_matches_upstream=(b.hex(),int(n))==(SOURCE_SHA,SOURCE_SIZE),installed_sha256=digest(actual),installed_bytes=len(actual),record_matches=(digest(actual),len(actual))==(b.hex(),int(n)),is_symlink=stat.S_ISLNK(before.st_mode),same_system_bundle_inode=(ps.st_dev,ps.st_ino)==(ss.st_dev,ss.st_ino),same_system_bundle_bytes=actual==sysdata,independent_wheel_verified=False)
def member_name(n):
 return len(n)<=240 and n and '\\' not in n and not n.startswith('/') and all(x not in ('','.','..') and re.fullmatch('[A-Za-z0-9_.+-]+',x) for x in n.rstrip('/').split('/'))
def wheel_members(raw,expected_sha,cert_sha,cert_size):
 # The production CLI supplies only pinned published constants. Parameters
 # permit synthetic negative tests without declaring synthetic wheel genuine.
 require(len(raw)<=CAP and digest(raw)==expected_sha,'wheel archive digest mismatch')
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist();require(1<=len(infos)<=64 and len({i.filename for i in infos})==len(infos),'wheel member count/duplicates')
  require(sum(i.file_size for i in infos)<=CAP,'wheel expanded size')
  files={}
  for i in infos:
   typ=(i.external_attr>>16)&0o170000
   require(i.filename==i.orig_filename and member_name(i.filename) and not i.flag_bits&1,'wheel member shape')
   if i.is_dir():
    require(i.file_size==0 and typ in (0,stat.S_IFDIR),'wheel directory shape');continue
   require(typ in (0,stat.S_IFREG) and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'wheel member type')
   b=z.read(i);require(len(b)==i.file_size,'wheel member length');files[i.filename]=b
  require(all(n.startswith('certifi/') or n.startswith(DIST) for n in files),'unexpected wheel root')
  r=DIST+'RECORD';m=DIST+'METADATA';w=DIST+'WHEEL'
  require({r,m,w,CERT}<=files.keys(),'required wheel members')
  metadata=email.parser.BytesParser().parsebytes(files[m]);wheel=email.parser.BytesParser().parsebytes(files[w])
  require(metadata.get_all('Name')==['certifi'] and metadata.get_all('Version')==[VERSION],'wheel metadata')
  require(wheel.get_all('Tag')==['py3-none-any'] and wheel.get_all('Root-Is-Purelib')==['true'],'wheel compatibility')
  rec=rows(files[r]);require(rec.keys()==files.keys() and rec[r]==('',''),'wheel RECORD coverage')
  for n,b in files.items():
   if n!=r:require(rec[n]==(record_hash(b),str(len(b))),'wheel RECORD mismatch')
  require((digest(files[CERT]),len(files[CERT]))==(cert_sha,cert_size),'wheel CA differs from upstream')
  return len(files)
def wheel(path):
 b=read_regular(path,CAP);n=wheel_members(b,WHEEL_SHA,SOURCE_SHA,SOURCE_SIZE)
 return dict(base(),scope='PUBLISHED_WHEEL_CONTENT_MATCH',wheel_name=WHEEL_NAME,wheel_sha256=digest(b),wheel_bytes=len(b),verified_members=n-1,wheel_record_self_unhashed=True,ca_sha256=SOURCE_SHA,ca_bytes=SOURCE_SIZE,independent_wheel_verified=True,publisher_attestation_independently_verified=False)
def main():
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True)
 for cmd in ('source','wheel','installed'):
  a=s.add_parser(cmd);a.add_argument('--require-external',action='store_true')
  if cmd!='installed':a.add_argument('path',type=pathlib.Path)
 a=p.parse_args()
 try:
  r=installed() if a.command=='installed' else (source(a.path) if a.command=='source' else wheel(a.path))
  sys.stdout.buffer.write(pretty(r));return 3 if a.require_external else 0
 except (OSError,ValueError,TypeError,KeyError,UnicodeError,RuntimeError,csv.Error,zipfile.BadZipFile,NotImplementedError,md.PackageNotFoundError):
  print('Dependency evidence refused; check pinned version, trusted input, package structure and hashes.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
