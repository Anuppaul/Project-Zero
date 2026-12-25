"""Independent filesystem cases and byte-for-byte native/C inventory parity."""
import csv,fcntl,importlib.util,json,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile
from layout import R,ROOT,fixture,layout
from decode import decode
spec=importlib.util.spec_from_file_location('kjtest',ROOT/'r23kj/test.py')
# KJ test imports layout by name, so use its helpers via path-isolated module loading.
sys.path.insert(0,str(ROOT/'r23kj'));old=sys.modules.pop('layout');spec2=importlib.util.spec_from_file_location('layout',ROOT/'r23kj/layout.py');kjl=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(kjl);sys.modules['layout']=kjl
KJ=importlib.util.module_from_spec(spec);spec.loader.exec_module(KJ);sys.modules['layout']=old;sys.path.pop(0)
K=KJ.K.K;N=R/'inventory-native';DIRS,FILES=fixture()
def invoke(p,exe=N,fd=None,stdout=sp.PIPE):
 return K.invoke(p,data=b'',exe=exe,fd=fd,stdout=stdout)
def snap(p):
 ans={}
 for x in p.rglob('*'):
  s=x.lstat();typ=stat.S_IFMT(s.st_mode)
  # Read may update atime; never compare atime.
  ans[str(x.relative_to(p))]=(s.st_mode,s.st_uid,s.st_ino,s.st_nlink,s.st_mtime_ns,x.read_bytes() if typ==stat.S_IFREG else os.readlink(x) if typ==stat.S_IFLNK else None)
 return ans
def make_stage(p,n):
 d=p/('.pz-stage-'+f'{n:032x}');d.mkdir(mode=0o700)
 for name in DIRS[1:]:(d/name).mkdir(mode=0o700)
 for name,(b,m) in FILES.items():f=d/name;f.write_bytes(b);f.chmod(m)
 return d
def make_journal(p,kind,nonce,expected,receipt=None):
 n=nonce.to_bytes(16,'little');name='.pz-kj-install' if kind==2 else ('.pz-kj-done-' if kind==3 else '.pz-kj-recovered-')+n.hex()
 j=p/name;j.mkdir(mode=0o700);ps=p.stat();js=j.stat()
 (j/'.pz-kj-intent').write_bytes(struct.pack('<8sQQQQ16sQ',b'PZKJ001\0',ps.st_dev,ps.st_ino,js.st_dev,js.st_ino,n,expected));(j/'.pz-kj-intent').chmod(0o600)
 if receipt is not None:(j/'.pz-kj-staged').write_bytes(receipt.encode()+b'\n');(j/'.pz-kj-staged').chmod(0o600)
 return j
def write_state(p,g,c,previous=None):
 f=p/'.pz-active';f.write_text(json.dumps(dict(current=c,generation=g,previous=previous),separators=(',',':'))+'\n');f.chmod(0o600)
def target(n,g):return '.pz-kl-q-'+n[10:]+'-'+str(g)
def retain(p,n,g):
 s=make_stage(p,n);q=p/target(s.name,g);s.rename(q);return q
def main(out,baseline):
 rows=[];exes=[N,baseline/'inventory-c-O0',baseline/'inventory-c-O3']
 def run(p,label,check=lambda d:True,fail=False,fd=None):
  before=snap(p);rs=[invoke(p,e,fd) for e in exes];a=rs[0]
  assert all((x.returncode,x.stdout,x.stderr)==(a.returncode,a.stdout,a.stderr) for x in rs),(label,[(x.returncode,len(x.stdout),x.stderr) for x in rs], [decode(x.stdout) if x.stdout else None for x in rs])
  assert snap(p)==before,label
  if fail:assert (a.returncode,a.stdout,a.stderr)==(1,b'',b''),(label,a)
  else:
   assert a.returncode==0 and not a.stderr,(label,a)
   d=decode(a.stdout);assert d['version']==2 and check(d),(label,d)
  rows.append((label,'pass','native + C O0 + C O3'))
 def item(d,n):return next(x for x in d['records'] if x['name']==str(n))
 def qcheck(d,q,flags=0,status=1):
  r=item(d,q.name)
  assert (r['kind'],r['status'],r['role'],r['flags'],r['expected'],r['receipt'])==(10,status,6 if status==1 and flags==0 else 7,flags,int(q.name[42:]),'.pz-stage-'+q.name[9:41]),r
  return True
 def qassert(q,flags=0,status=1):return lambda d:qcheck(d,q,flags,status) and bool(d['flags']&4)==bool(flags or status!=1)
 with tempfile.TemporaryDirectory() as td:
  base=pathlib.Path(td);seq=0
  def parent():
   nonlocal seq;seq+=1;p=base/str(seq);p.mkdir(mode=0o700);return p
  p=parent();run(p,'empty',lambda d:d['state']==0 and not d['records'] and not d['flags'])
  old=invoke(p,ROOT/'r23kk/inventory-native');assert old.returncode==0 and decode(old.stdout)['version']==1
  rows.append(('v1 original executable and decoder','pass','compatibility'))
  for g in (0,1,2,9223372036854775807):
   p=parent();s=make_stage(p,1);other=make_stage(p,2);name=s.name
   if g:
    prev=make_stage(p,3);write_state(p,g,other.name,prev.name if g>=2 else None)
   r=KJ.K.invoke(p,args=[str(g),name],data=b'',exe=ROOT/'r23kl/quarantine-native');assert r.returncode==0,r
   q=p/target(name,g);run(p,'real KL generation '+str(g),qassert(q))
   old=invoke(p,ROOT/'r23kk/inventory-native');assert old.returncode==0 and any(x['kind']==9 for x in decode(old.stdout)['records'])
  p=parent();q=retain(p,1,0);run(p,'valid retained',qassert(q))
  a=make_stage(p,2);run(p,'independent orphan',lambda d:qcheck(d,q) and item(d,a.name)['role']==4 and d['flags']==0)
  s=make_stage(p,1);run(p,'same source exists',lambda d:qcheck(d,q,1) and item(d,s.name)['flags']==1 and item(d,s.name)['role']==5 and d['flags']==4)
  q2=p/target(s.name,1);shutil.copytree(q,q2)
  run(p,'duplicate nonce source plus future',lambda d:qcheck(d,q,3) and qcheck(d,q2,35) and item(d,s.name)['flags']==3 and d['flags']==4)
  shutil.rmtree(s);run(p,'duplicate retained only',lambda d:qcheck(d,q,2) and qcheck(d,q2,34) and d['flags']==4)
  shutil.rmtree(q2);write_state(p,2,'.pz-stage-'+'0'*31+'1',a.name)
  run(p,'current reference missing source',lambda d:qcheck(d,q,4) and d['flags']==6)
  write_state(p,2,a.name,'.pz-stage-'+'0'*31+'1')
  run(p,'previous reference missing source',lambda d:qcheck(d,q,8) and d['flags']==5)
  write_state(p,2,a.name);j=make_journal(p,3,1,0,'.pz-stage-'+'0'*31+'1')
  run(p,'receipt points to retained only',lambda d:qcheck(d,q,16) and item(d,j.name)['flags']==3 and d['flags']==5)
  shutil.copytree(q,q2);run(p,'receipt multiple quarantine matches',lambda d:qcheck(d,q,18) and qcheck(d,q2,18) and item(d,j.name)['flags']==7)
  s=make_stage(p,1);run(p,'receipt stage and multiple retained',lambda d:qcheck(d,q,19) and qcheck(d,q2,19) and item(d,j.name)['flags']==6 and item(d,s.name)['flags']==3 and item(d,s.name)['role']==3)
  shutil.rmtree(q2);shutil.rmtree(s);shutil.rmtree(j)
  (p/'.pz-active').write_bytes(b'invalid');run(p,'unknown state',qassert(q,64))
  (p/'.pz-active').unlink();q.rename(q2);run(p,'future in empty state',qassert(q2,32));q2.rename(q)
  # Actual name boundaries and malformed reserved names, exact ASCII lower-case.
  for bad in ('','00','01','-1','+1','1x','9223372036854775808','18446744073709551615','9'*20):
   f=p/('.pz-kl-q-'+'a'*32+'-'+bad);f.touch()
   run(p,'malformed generation '+repr(bad),lambda d:any(x['kind']==9 and not x['name'] for x in d['records']) and d['flags']==4 and qcheck(d,q));f.unlink()
  for bad in ('.pz-kl-q-'+'A'*32+'-0','.pz-kl-q-'+'g'*32+'-0','.pz-kl-q-'+'a'*31+'-0','.pz-kl-q-'+'a'*33+'-0','.pz-kl-q-'+'a'*32+'+0','.pz-kl-q-'+'a'*32+'-0\n'):
   f=p/bad;f.touch();run(p,'malformed name '+repr(bad),lambda d:any(x['kind']==9 for x in d['records']) and d['flags']==4);f.unlink()
  # Every pinned file and directory, exact retained bytes and metadata.
  p=parent();q=retain(p,12,0)
  for name,(b,m) in FILES.items():
   f=q/name
   if b:
    x=bytearray(b);x[len(x)//2]^=1;f.write_bytes(x);run(p,'retained byte '+name,qassert(q,0,3));f.write_bytes(b)
   f.write_bytes(b+b'X');run(p,'retained size '+name,qassert(q,0,3));f.write_bytes(b)
   f.chmod(0o600 if m!=0o600 else 0o644);run(p,'retained mode '+name,qassert(q,0,3));f.chmod(m)
   f.unlink();run(p,'retained missing '+name,qassert(q,0,3));f.write_bytes(b);f.chmod(m)
  for name in DIRS:
   f=q/name;f.chmod(0o755);run(p,'retained dir mode '+name,qassert(q,0,3));f.chmod(0o700)
   (f/'extra').touch();run(p,'retained dir extra '+name,qassert(q,0,3));(f/'extra').unlink()
  f=q/next(iter(FILES));dest=p/'link'
  os.link(f,dest);run(p,'retained hardlink',qassert(q,0,3));dest.unlink()
  f.rename(dest);f.symlink_to(dest);run(p,'retained symlink child',qassert(q,0,3));f.unlink();dest.rename(f)
  f.rename(dest);os.mkfifo(f);run(p,'retained FIFO child',qassert(q,0,3));f.unlink();dest.rename(f)
  q.rename(dest);q.symlink_to(dest);run(p,'retained root symlink',qassert(q,0,3));q.unlink();os.mkfifo(q);run(p,'retained root FIFO',qassert(q,0,3));q.unlink();q.touch();run(p,'retained root regular',qassert(q,0,3));q.unlink();dest.rename(q)
  run(p,'retained restored exact fixture',qassert(q))
  p=parent();a=make_stage(p,1);b=make_stage(p,2);write_state(p,2,a.name,b.name)
  run(p,'current previous exact',lambda d:d['flags']==3)
  shutil.rmtree(b);run(p,'missing previous ambiguity',lambda d:d['flags']==5)
  j=make_journal(p,3,2,0,b.name);run(p,'missing receipt no retained',lambda d:item(d,j.name)['flags']==1 and d['flags']==5)
  q=retain(p,3,2);live=make_journal(p,2,4,2);run(p,'unidentified journal global ambiguity',lambda d:qcheck(d,q) and d['flags']==5 and item(d,live.name)['status']==2)
  fd=os.open(live,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX);run(p,'busy journal global ambiguity',lambda d:qcheck(d,q) and item(d,live.name)['status']==4);os.close(fd)
  # Real KL interrupted operations (parent lock + before/after rename, sync).
  spec=importlib.util.spec_from_file_location('kl_layout',ROOT/'r23kl/layout.py');kl=importlib.util.module_from_spec(spec);spec.loader.exec_module(kl)
  sys.path.insert(0,str(ROOT/'r23kl'));old=sys.modules['layout'];sys.modules['layout']=kl
  spec=importlib.util.spec_from_file_location('kl_test',ROOT/'r23kl/test.py');KT=importlib.util.module_from_spec(spec);spec.loader.exec_module(KT);sys.modules['layout']=old;sys.path.pop(0)
  for phase in ('before-rename','after-rename','after-sync'):
   p=parent();s=make_stage(p,1);q=p/target(s.name,0);exe=base/phase;exe.write_bytes(kl.layout(phase));exe.chmod(0o755)
   c=KT.stopped(p,exe,(0,s.name));run(p,'real KL lock '+phase,fail=True);assert KT.finish(c)[0]==-signal.SIGKILL
   run(p,'real KL killed '+phase,(lambda d:item(d,s.name)['role']==4 and d['flags']==0) if phase=='before-rename' else qassert(q))
  p=parent()
  for i in range(256):(p/('.pz-unknown-'+str(i))).touch()
  run(p,'maximum 256 records',lambda d:len(d['records'])==256 and d['flags']==4);(p/'overflow').touch();run(p,'257 entries refused',fail=True)
  p=parent();fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_SH);run(p,'parent busy',fail=True);os.close(fd)
  with tempfile.TemporaryFile() as f:run(p,'regular fd3',fail=True,fd=f.fileno())
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','result','implementations'));w.writerows(rows)
 print(len(rows),'KM cases passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
