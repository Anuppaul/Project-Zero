"""External regression and parity harness; no runtime dependency."""
import csv,fcntl,gzip,os,pathlib,random,shutil,signal,stat,subprocess as sp,sys,tempfile,time
from catalog import *
from layout import layout
NATIVE=R/'kit-install-native'
COMP,PLAIN,DIRS,FILES=bundle()
def snap(p):
 result={}
 for q in p.rglob('*'):
  s=q.lstat();typ=stat.S_IFMT(s.st_mode)
  result[str(q.relative_to(p))]=(s.st_mode,s.st_uid,s.st_ino,s.st_nlink,s.st_mtime_ns,q.read_bytes() if typ==stat.S_IFREG else os.readlink(q) if typ==stat.S_IFLNK else None)
 return result
def invoke(p,exe,args,data=b'',fd=None,stdout=sp.PIPE,pre=None):
 own=fd is None;fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY) if own else fd;dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  def setup():
   os.dup2(fd,3,inheritable=True)
   if pre:pre()
  return sp.run([exe,*args],input=data,stdout=stdout,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=setup,env={'PATH':''},timeout=35)
 finally:
  if own:os.close(fd)
  if dummy is not None:os.close(dummy)
def ack(cmd,name=''):
 return (cmd+(' '+name if name else '')+'\n').encode()
def check(r,want):
 assert (r.returncode,r.stdout,r.stderr)==(0 if want else 1,want,b''),(r,want)
def tree(p):
 assert p.is_dir() and not p.is_symlink()
 assert {str(x.relative_to(p)) for x in p.rglob('*')}==set(DIRS[1:])|set(FILES)
 for d in DIRS:
  s=(p/d).lstat();assert stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700 and s.st_uid==os.getuid()
 for d,(off,n,m,_) in FILES.items():
  q=p/d;s=q.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==m and s.st_uid==os.getuid() and q.read_bytes()==PLAIN[off:off+n]
def main(out,base):
 rows=[];exes=[NATIVE,base/'install-c-O0',base/'install-c-O3']
 def record(label,impl='native + C O0 + C O3'):rows.append((label,'pass',impl))
 def same(p,label,args,want=b'',data=b'',fd=None):
  before=snap(p)
  for e in exes:
   check(invoke(p,e,args,data,fd),want);assert snap(p)==before,label
  record(label)
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);p=t/'parent';p.mkdir(mode=0o700)
  same(p,'empty inspect',['inspect'],ack('EMPTY'))
  same(p,'empty publish',['publish'])
  for e in exes:
   check(invoke(p,e,['stage'],COMP,pre=lambda:os.umask(0o777)),ack('STAGED',STAGE));tree(p/STAGE)
   assert not (p/DEST).exists()
   old=snap(p/STAGE);ino=(p/STAGE).stat().st_ino
   check(invoke(p,e,['inspect']),ack('OBSERVED_STAGE',STAGE))
   check(invoke(p,e,['publish']),ack('PUBLISHED',DEST));assert not (p/STAGE).exists() and (p/DEST).stat().st_ino==ino and snap(p/DEST)==old
   tree(p/DEST);check(invoke(p,e,['inspect']),ack('OBSERVED_PUBLISHED',DEST));shutil.rmtree(p/DEST)
   record('exact stage/publish/inspect under hostile umask',e.name)
  for args in ([],['unknown'],['stage','extra'],['publish','extra'],['inspect','extra']):
   same(p,'argument '+repr(args),args)
  for n,b in enumerate([b'',COMP[:-1],COMP+b'X',COMP[:100],b'\0'*len(COMP),gzip.compress(PLAIN,mtime=1),gzip.compress(b'../outside')]):
   same(p,'invalid archive '+str(n),['stage'],data=b)
  rng=random.Random(23017)
  for pos in sorted(set([0,1,9,len(COMP)-1,*rng.sample(range(len(COMP)),128)])):
   b=bytearray(COMP);b[pos]^=1;same(p,'archive mutation '+str(pos),['stage'],data=bytes(b))
  for name in (STAGE,DEST):
   q=p/name
   for kind in ('file','symlink','fifo','directory'):
    if kind=='file':q.write_bytes(b'KEEP')
    elif kind=='symlink':q.symlink_to(t/'outside')
    elif kind=='fifo':os.mkfifo(q)
    else:q.mkdir();(q/'sentinel').write_bytes(b'KEEP')
    same(p,'collision '+name+' '+kind,['stage'],data=COMP)
    same(p,'inspect invalid '+name+' '+kind,['inspect'])
    same(p,'publish invalid '+name+' '+kind,['publish'])
    if kind=='directory':shutil.rmtree(q)
    else:q.unlink()
  check(invoke(p,NATIVE,['stage'],COMP),ack('STAGED',STAGE));s=p/STAGE
  same(p,'valid staged observation',['inspect'],ack('OBSERVED_STAGE',STAGE))
  same(p,'stage conflict',['stage'],data=COMP)
  (p/DEST).write_bytes(b'KEEP')
  same(p,'publish conflict',['publish']);same(p,'ambiguous inspection',['inspect']);(p/DEST).unlink()
  for name in FILES:
   q=s/name;b=q.read_bytes();m=stat.S_IMODE(q.stat().st_mode)
   for kind in ('content','length','mode','missing','symlink','hardlink'):
    if kind=='content':q.write_bytes(bytes([b[0]^1])+b[1:])
    elif kind=='length':q.write_bytes(b+b'X')
    elif kind=='mode':q.chmod(m^0o100)
    elif kind=='missing':q.unlink()
    elif kind=='symlink':q.unlink();q.symlink_to(t/'outside')
    else:os.link(q,t/'hardlink')
    for cmd in ('inspect','publish'):same(p,cmd+' '+name+' '+kind,[cmd])
    if kind=='hardlink':(t/'hardlink').unlink()
    else:
     if q.is_symlink():q.unlink()
     q.write_bytes(b);q.chmod(m)
  for name in DIRS:
   q=s/name;q.chmod(0o755)
   for cmd in ('inspect','publish'):same(p,cmd+' bad dir mode '+name,[cmd])
   q.chmod(0o700)
   x=q/'unlisted';x.write_bytes(b'X')
   for cmd in ('inspect','publish'):same(p,cmd+' unlisted '+name,[cmd])
   x.unlink()
  p.chmod(0o755);same(p,'parent mode',['inspect']);p.chmod(0o700)
  fd=os.open('/dev/null',os.O_RDONLY)
  try:same(p,'parent regular descriptor',['inspect'],fd=fd)
  finally:os.close(fd)
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);same(p,'parent busy',['inspect'])
  finally:os.close(fd)
  shutil.rmtree(s)
  for e in exes:
   with open('/dev/full','wb') as f:
    r=invoke(p,e,['stage'],COMP,stdout=f);assert r.returncode==1;tree(p/STAGE)
    r=invoke(p,e,['publish'],stdout=f);assert r.returncode==1;tree(p/DEST)
   shutil.rmtree(p/DEST);record('ack failure retains namespace',e.name)
  def interrupted(phase,cmd,observed):
   e=t/'probe';e.write_bytes(layout(phase));e.chmod(0o755)
   if cmd=='publish':check(invoke(p,NATIVE,['stage'],COMP),ack('STAGED',STAGE))
   fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
   try:
    with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as output:
     if cmd=='stage':inp.write(COMP);inp.seek(0)
     child=sp.Popen([e,cmd],stdin=inp,stdout=output,stderr=sp.DEVNULL,pass_fds=(fd,3),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
     try:
      end=time.monotonic()+10
      while time.monotonic()<end:
       pid,st=os.waitpid(child.pid,os.WUNTRACED|os.WNOHANG)
       if pid:break
       time.sleep(.005)
      assert pid and os.WIFSTOPPED(st),(phase,st)
      check(invoke(p,NATIVE,['inspect']),b'')
     finally:
      child.kill();child.wait(timeout=5)
     output.seek(0);assert output.read()==b''
   finally:os.close(fd)
   check(invoke(p,NATIVE,['inspect']),observed)
   if observed==ack('EMPTY'):assert not list(p.iterdir())
   elif observed==ack('OBSERVED_PUBLISHED',DEST):tree(p/DEST)
   elif observed==ack('OBSERVED_STAGE',STAGE):tree(p/STAGE);assert not (p/DEST).exists()
   else:assert (p/STAGE).exists() and not (p/DEST).exists()
   for q in p.iterdir():shutil.rmtree(q)
   record('SIGKILL at '+phase,'native probe')
  for phase in ('input-admitted','input-sealed','decoder-complete','expanded-admitted'):interrupted(phase,'stage',ack('EMPTY'))
  for phase in ('stage-created','file-1','file-7'):interrupted(phase,'stage',b'')
  for phase in ('files-complete','verified','stage-synced'):interrupted(phase,'stage',ack('OBSERVED_STAGE',STAGE))
  interrupted('before-rename','publish',ack('OBSERVED_STAGE',STAGE))
  for phase in ('after-rename','after-parent-sync'):interrupted(phase,'publish',ack('OBSERVED_PUBLISHED',DEST))
  for phase,cmd in [('fail-file-sync','stage'),('fail-stage-sync','stage'),('fail-publish-sync','publish')]:
   e=t/'probe';e.write_bytes(layout(phase));e.chmod(0o755)
   if cmd=='publish':check(invoke(p,NATIVE,['stage'],COMP),ack('STAGED',STAGE))
   check(invoke(p,e,[cmd],COMP if cmd=='stage' else b''),b'')
   assert (p/(DEST if cmd=='publish' else STAGE)).exists()
   for q in p.iterdir():shutil.rmtree(q)
   record('injected '+phase,'native probe')
 with open(out,'w',newline='') as f:w=csv.writer(f);w.writerow(['case','status','implementations']);w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
