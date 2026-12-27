"""External wheel/installation comparison. No package import/install or trust-store changes."""
import argparse,importlib.metadata as md,io,json,os,pathlib,re,stat,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28bm'))
import dependency_review as D
R=D.DIST+'RECORD'
SCOPE='PZDBES-PUBLISHED-WHEEL-INSTALLATION-COMPARE-1'
def require(ok,msg):D.require(ok,msg)
def read_regular(p):
 before=p.lstat();require(stat.S_ISREG(before.st_mode) and 0<=before.st_size<=D.CAP,'file shape')
 if before.st_size:return D.read_regular(p,D.CAP)
 fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  require(D.meta(os.fstat(fd))==D.meta(before) and os.read(fd,1)==b'' and D.meta(os.fstat(fd))==D.meta(before)==D.meta(p.lstat()),'empty file changed')
  return b''
 finally:os.close(fd)
def name(n):
 return D.member_name(n) and not n.endswith('/') and (n.startswith('certifi/') or n.startswith(D.DIST))
def inventory(root):
 # Only the package and its dist-info directories; no following directory
 # links, no reads outside the package except the explicit CA bundle.
 found={};directories=[]
 def walk(p,depth):
  require(depth<=8 and len(found)<=64 and len(directories)<64,'inventory bound');directories.append(p)
  st=p.lstat();require(stat.S_ISDIR(st.st_mode) and not p.is_symlink(),'directory shape')
  entries=sorted(p.iterdir())
  require(len(entries)<=64,'directory count')
  for q in entries:
   info=q.lstat()
   if stat.S_ISDIR(info.st_mode):walk(q,depth+1)
   else:
    n=q.relative_to(root).as_posix()
    require(name(n) and (stat.S_ISREG(info.st_mode) or (n==D.CERT and stat.S_ISLNK(info.st_mode))),'member type')
    require(n not in found and len(found)<64,'member count')
    found[n]=D.meta(info)
  require(D.meta(p.lstat())==D.meta(st),'inventory changed')
 for sub in ('certifi',D.DIST.rstrip('/')):walk(root/sub,0)
 return found
def local_member(root,n):
 require(name(n),'member name')
 p=root/n;st=p.lstat()
 if stat.S_ISLNK(st.st_mode):
  require(n==D.CERT,'unexpected link')
  q=p.resolve(strict=True);system=pathlib.Path('/etc/ssl/certs/ca-certificates.crt').resolve(strict=True)
  # Only known public system CA bundle. No arbitrary symlink dereference.
  require(q==system,'unexpected CA target')
  b=read_regular(q)
  require(D.meta(p.lstat())==D.meta(st) and p.resolve(strict=True)==q,'CA link changed')
  return b,True
 return read_regular(p),False
def compare(raw,root):
 D.wheel_members(raw,D.WHEEL_SHA,D.SOURCE_SHA,D.SOURCE_SIZE)
 return compare_verified(raw,root)
def compare_verified(raw,root):
 # Internal comparison after caller independently admits exact wheel bytes.
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  members={i.filename:z.read(i) for i in z.infolist() if not i.is_dir()}
 upstream=D.rows(members[R])
 before=inventory(root)
 require(R in before,'installed RECORD missing')
 installed_raw,_=local_member(root,R);installed=D.rows(installed_raw)
 require(len(installed)<=64 and all(name(n) for n in installed),'installed RECORD path')
 require(set(installed)==set(before) and set(members)<=set(installed),'inventory mismatch')
 observations=[]
 for n in sorted(members):
  actual,link=local_member(root,n);expected=members[n]
  observations.append(dict(path=n,upstream_bytes=len(expected),upstream_sha256=D.digest(expected),
    installed_bytes=len(actual),installed_sha256=D.digest(actual),content_matches=actual==expected,
    installed_record_matches_wheel=installed[n]==upstream[n],installed_record_matches_content=installed[n]==(D.record_hash(actual),str(len(actual))) if n!=R else None,
    is_symlink=link))
 extras=[]
 for n in sorted(set(installed)-set(members)):
  actual,link=local_member(root,n);h,size=installed[n];require(not link,'unexpected extra link')
  require((not h and not size) or bool(re.fullmatch(r'sha256=[A-Za-z0-9_-]{43}',h)) and size.isascii() and size.isdecimal(),'extra RECORD shape')
  extras.append(dict(path=n,bytes=len(actual),record_has_hash=bool(h),record_matches_content=(h,size)==(D.record_hash(actual),str(len(actual))) if h else None))
 require(inventory(root)==before and local_member(root,R)[0]==installed_raw,'installed inventory changed')
 hashed=[r for r in observations if r['path']!=R]
 return dict(schema=SCOPE,scope='PUBLISHED_WHEEL_AND_CURRENT_INSTALLATION',version=D.VERSION,wheel_sha256=D.digest(raw),wheel_bytes=len(raw),
  independent_wheel_verified=D.digest(raw)==D.WHEEL_SHA,installation_authorization_verified=False,gate_promoted=False,dependency_gate='BLOCKED',production='NOT_ACCEPTED',project_complete=False,
  upstream_hashed_members=len(hashed),matching_hashed_members=sum(r['content_matches'] for r in hashed),
  mismatched_hashed_members=[r['path'] for r in hashed if not r['content_matches']],
  installed_record_expected_values_match=sum(r['installed_record_matches_wheel'] for r in hashed),installed_record_rows=len(installed),
  wheel_record_is_install_specific=True,extra_installed_members=extras,unrecorded_members=0,members=observations)
def run(path):
 raw=D.read_regular(path,D.CAP);d=md.distribution('certifi');require(d.version==D.VERSION,'different installed version')
 return compare(raw,pathlib.Path(d.locate_file('')).resolve(strict=True))
def main():
 p=argparse.ArgumentParser();p.add_argument('wheel',type=pathlib.Path);p.add_argument('--require-external',action='store_true');a=p.parse_args()
 try:
  sys.stdout.buffer.write(D.pretty(run(a.wheel)));return 3 if a.require_external else 0
 except (OSError,ValueError,TypeError,KeyError,RuntimeError,zipfile.BadZipFile,md.PackageNotFoundError):
  print('Comparison refused: verify exact published wheel, package version and complete private observation.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
