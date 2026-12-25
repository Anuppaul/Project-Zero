"""Four-way policy differential, exact sealed seed/FD, real no-procfs chroot."""
from parity import A,stage
from layout import layout,R
from authority import install
import csv,ctypes,fcntl,os,pathlib,random,shutil,signal,stat,subprocess as sp,sys,tempfile,time
ROOT=R.parent;NATIVE=R/'lifecycle-native';LEGACY=ROOT/'r23kd/lifecycle-native'
def state(g,c,p=None):return A.encode(dict(generation=g,current=c,previous=p))
def put(root,v,residue=False):
 for n in (A.STATE,A.PENDING):(root/n).unlink(missing_ok=True)
 if v is not None:
  p=root/A.STATE;p.write_bytes(v);p.chmod(0o600)
 if residue:
  p=root/A.PENDING;p.write_bytes(b'partial');p.chmod(0o600)
def snap(root):
 return tuple((p.read_bytes(),stat.S_IMODE(p.stat().st_mode)) if p.exists() else None for p in (root/A.STATE,root/A.PENDING))
def invoke(e,root,*args,pre=None,jail=None,stdout=sp.PIPE):
 cmd=[str(e),str(root),*map(str,args)]
 if jail:cmd=['/usr/bin/unshare','-Ur','/usr/sbin/chroot',str(jail),*cmd]
 return sp.run(cmd,stdin=sp.DEVNULL,stdout=stdout,stderr=sp.PIPE,timeout=15,env={'PATH':'','LC_ALL':'C'},preexec_fn=pre)
def success(r,want):assert (r.returncode,r.stdout,r.stderr)==(0,want,b''),(r.returncode,r.stdout,r.stderr)
def refuse(r):assert r.returncode==1 and not r.stdout,(r.returncode,r.stdout,r.stderr)
def exact_tree(root):
 return {str(p.relative_to(root)):(p.lstat().st_mode,p.lstat().st_ino,p.read_bytes() if p.is_file() else None) for p in root.rglob('*') if p.name not in (A.STATE,A.PENDING)}
def main(out,base):
 heads={'KD':LEGACY,'KW':NATIVE,'C-O0':base/'lifecycle-c-O0','C-O3':base/'lifecycle-c-O3'};rows=[];rng=random.Random(2323)
 def ok(label,impl='all four'):rows.append((label,impl,'pass'))
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);root=t/'parent';root.mkdir(mode=0o700);a,b,c=[stage(root).name for _ in range(3)];good=state(2,b,a)
  def diff(label,prior,residue,args):
   results=[]
   for k,e in heads.items():
    put(root,prior,residue);r=invoke(e,root,*args);assert r.returncode in (0,1) and (r.returncode!=0 or not r.stderr)
    results.append((r.returncode,r.stdout,snap(root)))
   assert len(set(results))==1,(label,args,results);ok(label);return results[0]
  for i in range(320):
   g=rng.choice([1,2,3,9,99,2**63-2,2**63-1]);cur=rng.choice([a,b,c]);prev=rng.choice([None,*[n for n in (a,b,c) if n!=cur]]) if g>=2 else None
   prior=rng.choice([None,state(g,cur,prev),state(g,cur,prev),b'{}',state(g,cur,prev)+b'\n'])
   op=rng.choice(['activate','status','recover','rollback']);args=[op]
   if op in ('activate','rollback'):args.append(rng.choice([0,1,g,max(0,g-1),g+1,'02','+2']))
   if op=='activate':args.append(rng.choice([a,b,c,'.pz-stage-'+'0'*32,'../x','']))
   diff('seeded state/operation '+str(i),prior,bool(rng.randrange(2)),args)
  for i in range(len(good)):
   diff('truncated pointer '+str(i),good[:i],True,['recover'])
  for i in range(96):
   z=bytearray(good);at=rng.randrange(len(z));z[at]^=1<<rng.randrange(8);diff('pointer bit '+str(i),bytes(z),True,['rollback','2'])
  for target in (a,b):
   for f in sorted((root/target).rglob('*')):
    if not f.is_file():continue
    data=f.read_bytes();f.write_bytes(bytes([data[0]^1])+data[1:] if data else b'x')
    try:
     for args in (['status'],['recover'],['activate','2',c],['rollback','2']):
      diff('corrupt '+('previous' if target==a else 'current')+' '+str(f.relative_to(root/target))+' '+args[0],good,True,args)
    finally:f.write_bytes(data)
  for rel in ('','tools','profile'):
   f=root/b/rel/'extra';f.write_bytes(b'extra')
   try:diff('extra '+rel,good,True,['recover'])
   finally:f.unlink()
  for k,e in heads.items():
   for mode in (0,0o200,0o400,0o600,0o644,0o700):
    put(root,good,True);(root/A.PENDING).chmod(mode);inode=(root/A.PENDING).stat().st_ino
    r=invoke(e,root,'recover')
    if mode&~0o600:refuse(r);assert (root/A.PENDING).stat().st_ino==inode
    else:success(r,good);assert not (root/A.PENDING).exists()
    assert (root/A.STATE).read_bytes()==good;ok('pending mode '+oct(mode),k)
   put(root,good);with_before=exact_tree(root)
   with open('/dev/full','wb') as f:r=invoke(e,root,'rollback',2,stdout=f);assert r.returncode==1
   assert snap(root)==((state(3,a),0o600),None) and exact_tree(root)==with_before;ok('uncertain ack retains publication',k)
  # Actual syscall constraints, distinguish inherited KD dependency.
  put(root,good,True);success(invoke(NATIVE,root,'status',pre=lambda:install((81,))),good);ok('fchdir denial success','KW')
  refuse(invoke(LEGACY,root,'status',pre=lambda:install((81,))));ok('fchdir denial refusal','KD')
  for n in (437,319,322,33,436,217):
   before=snap(root);refuse(invoke(NATIVE,root,'recover',pre=lambda:install((n,))));assert snap(root)==before;ok('read-only refusal syscall '+str(n),'KW')
  for n in (74,264):
   put(root,good);r=invoke(NATIVE,root,'rollback',2,pre=lambda:install((n,)));refuse(r);assert (root/A.STATE).read_bytes()==good and (root/A.PENDING).read_bytes()==state(3,a);ok('publication failure preserves committed pointer '+str(n),'KW')
  # Probe exact image and FD identity at outer/child stop checkpoints.
  libc=ctypes.CDLL(None,use_errno=True);assert libc.prctl(36,1,0,0,0)==0
  put(root,good)
  for phase in ('seed-sealed','child-fd'):
   e=t/'probe';e.write_bytes(layout(phase));e.chmod(0o755)
   proc=sp.Popen([e,root,'status'],stdout=sp.PIPE,stderr=sp.PIPE)
   child=None
   try:
    end=time.monotonic()+5
    while time.monotonic()<end:
     if phase=='seed-sealed':
      if 'State:\tT' in pathlib.Path(f'/proc/{proc.pid}/status').read_text():child=proc.pid;break
     else:
      for q in pathlib.Path('/proc').iterdir():
       if not q.name.isdecimal():continue
       try:s=(q/'status').read_text()
       except (FileNotFoundError,PermissionError,ProcessLookupError):continue
       if f'PPid:\t{proc.pid}\n' in s and 'State:\tT' in s:child=int(q.name);break
      if child:break
     assert proc.poll() is None;time.sleep(.002)
    assert child
    matches=[]
    for fd in pathlib.Path(f'/proc/{child}/fd').iterdir():
     if 'memfd:pz-kw-fd-verifier' in os.readlink(fd):
      with fd.open('rb') as f:assert fcntl.fcntl(f,1034)==63 and f.read()==(ROOT/'r23kt/verify-profile-fd').read_bytes()
      matches.append(fd)
    assert len(matches)==1
    if phase=='child-fd':
     got=os.stat(f'/proc/{child}/fd/3');want=(root/b/'profile').stat();assert (got.st_dev,got.st_ino)==(want.st_dev,want.st_ino)
    os.kill(child,signal.SIGCONT);o,err=proc.communicate(timeout=12);success(sp.CompletedProcess([],proc.returncode,o,err),good);ok('sealed KT '+phase,'KW probe')
   finally:
    if proc.poll() is None:proc.kill();proc.communicate(timeout=5)
  # Actual chroot: use two genuinely KV-created signed stages.
  jail=t/'jail';jail.mkdir(mode=0o700);jp=jail/'parent';jp.mkdir(mode=0o700)
  import importlib.util
  spec=importlib.util.spec_from_file_location('_kv_fixture',ROOT/'r23kv/test.py');kv=importlib.util.module_from_spec(spec);spec.loader.exec_module(kv)
  aa,bb=[kv.good(kv.invoke(jp),jp).name for _ in range(2)]
  for k,e in heads.items():shutil.copy2(e,jail/k)
  def runj(k,*args):return invoke('/'+k,'/parent',*args,jail=jail)
  def life(k):
   put(jp,None);success(runj(k,'status'),A.encode(A.EMPTY));success(runj(k,'activate',0,aa),state(1,aa));success(runj(k,'activate',1,bb),state(2,bb,aa))
   (jp/A.PENDING).write_bytes(b'torn');(jp/A.PENDING).chmod(0o600);success(runj(k,'status'),state(2,bb,aa));assert (jp/A.PENDING).exists();success(runj(k,'recover'),state(2,bb,aa));assert not (jp/A.PENDING).exists()
   success(runj(k,'rollback',2),state(3,aa));ok('no-procfs full lifecycle',k)
   f=jp/aa/'profile/ABI.md';data=f.read_bytes();f.write_bytes(bytes([data[0]^1])+data[1:]);refuse(runj(k,'status'));f.write_bytes(data);ok('no-procfs corruption refusal',k)
  life('KW');assert not (jail/'lib').exists() and not (jail/'lib64').exists();ok('no signature/shared libraries','KW')
  put(jp,None);refuse(runj('KD','activate',0,aa));assert not (jp/A.STATE).exists();ok('legacy no-procfs refusal','KD')
  for path in ('/lib64/ld-linux-x86-64.so.2','/lib/x86_64-linux-gnu/libc.so.6'):
   dest=jail/path.lstrip('/');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
  for k in ('C-O0','C-O3'):life(k)
  assert not (jail/'proc').exists();ok('actual no procfs directory','fixture')
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementations','result'));w.writerows(rows)
 print(len(rows),'matched differential/authority/chroot groups passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
