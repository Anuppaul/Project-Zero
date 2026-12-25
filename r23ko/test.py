"""Independent filesystem cases and byte-for-byte native/C inventory parity."""
import csv,fcntl,importlib.util,json,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile
from layout import R,ROOT,layout,PINS,COMMANDS,components
spec_m=importlib.util.spec_from_file_location("km_layout",ROOT/"r23km/layout.py");ML=importlib.util.module_from_spec(spec_m);spec_m.loader.exec_module(ML);fixture=ML.fixture
spec_d=importlib.util.spec_from_file_location("km_decode",ROOT/"r23km/decode.py");DM=importlib.util.module_from_spec(spec_d);spec_d.loader.exec_module(DM)
import time
spec=importlib.util.spec_from_file_location('kjtest',ROOT/'r23kj/test.py')
# KJ test imports layout by name, so use its helpers via path-isolated module loading.
sys.path.insert(0,str(ROOT/'r23kj'));old=sys.modules.pop('layout');spec2=importlib.util.spec_from_file_location('layout',ROOT/'r23kj/layout.py');kjl=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(kjl);sys.modules['layout']=kjl
KJ=importlib.util.module_from_spec(spec);spec.loader.exec_module(KJ);sys.modules['layout']=old;sys.path.pop(0)
K=KJ.K.K;N=R/'sdk-native';DIRS,FILES=fixture()
def invoke(p,args,exe=N,fd=None,stdout=sp.PIPE,data=b''):
 return KJ.K.invoke(p,args=list(map(str,args)),data=data,exe=exe,fd=fd,stdout=stdout)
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
def stopped(p,exe,args):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  c=sp.Popen([exe,*map(str,args)],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
  end=time.monotonic()+10
  while time.monotonic()<end:
   pid,st=os.waitpid(c.pid,os.WUNTRACED|os.WNOHANG)
   if pid:
    assert os.WIFSTOPPED(st),(exe,st);return c
   time.sleep(.002)
  c.kill();c.wait();raise AssertionError('probe timeout')
 finally:
  os.close(fd)
  if dummy is not None:os.close(dummy)
def finish(c,kill=True):
 c.send_signal(signal.SIGKILL if kill else signal.SIGCONT);out,err=c.communicate(timeout=15);assert not err;return c.returncode,out
# Independent direct invocation table. KD receives explicit filesystem path, not wrapper cwd.
def direct(p,args,data=b''):
 cmd,*rest=map(str,args)
 if cmd in ('status','recover-state','activate','rollback'):
  return sp.run([ROOT/PINS['kd'][0],p,{'recover-state':'recover'}.get(cmd,cmd),*rest],input=data,capture_output=True,timeout=30)
 k,front={'install':('kj',['install']),'recover-install':('kj',['recover']),'inventory':('km',[]),'quarantine':('kl',[]),'inspect-quarantine':('kl',['inspect']),'restore':('kn',[]),'inspect-restore':('kn',['inspect'])}[cmd]
 return invoke(p,[*front,*rest],ROOT/PINS[k][0],data=data)
def original(q):return '.pz-stage-'+q[9:41]
def result(r):return r.returncode,r.stdout,r.stderr
def normalized(p):
 return {k:(v[0],v[1],v[3],v[5]) for k,v in snap(p).items()}
def main(out,baseline):
 rows=[];exes=[N,baseline/'sdk-c-O0',baseline/'sdk-c-O3']
 def ok(label,impl='native + C O0 + C O3 + direct'):rows.append((label,'pass',impl))
 def expected(p,label,args,want=None,data=b'',read_only=True):
  b=snap(p);a=direct(p,args,data);assert snap(p)==b,label
  if want is not None:assert result(a)==want,(label,a)
  for e in exes:
   r=invoke(p,args,e,data=data);assert result(r)==result(a),(label,e,r,a)
   if read_only:assert snap(p)==b,label
  ok(label)
 def bad(p,label,args,fd=None):
  b=snap(p)
  for e in exes:
   r=invoke(p,args,e,fd=fd);assert result(r)==(1,b'',b''),(label,e,r);assert snap(p)==b
  ok(label,'native + C O0 + C O3')
 with tempfile.TemporaryDirectory() as td:
  base=pathlib.Path(td);seq=0
  def parent():
   nonlocal seq;seq+=1;p=base/str(seq);p.mkdir(mode=0o700);return p
  p=parent()
  expected(p,'empty status',('status',),(0,b'{"current":null,"generation":0,"previous":null}\n',b''))
  expected(p,'clean install recovery',('recover-install',),(0,b'CLEAN\n',b''))
  expected(p,'empty inventory',('inventory',))
  expected(p,'missing quarantine source',('quarantine',0,'.pz-stage-'+'0'*32))
  expected(p,'inspect absent quarantine pair',('inspect-quarantine',0,'.pz-stage-'+'0'*32))
  expected(p,'missing restore source',('restore',0,'.pz-kl-q-'+'0'*32+'-0'))
  expected(p,'inspect absent restore pair',('inspect-restore','.pz-kl-q-'+'0'*32+'-0'))
  for cmd,n,_,_ in COMMANDS:
   wrong=[cmd]+['0']*(n+1);bad(p,'arity extra '+cmd,wrong)
   if n:bad(p,'arity missing '+cmd,[cmd]+['0']*(n-1))
  for badname in ('','STATUS','statusx','recover','install;touch injected','../status','--help','-h','inventory\n','inspect','x'*1024):
   bad(p,'invalid dispatch '+repr(badname),[badname])
  bad(p,'argc one',())
  for g in ('','00','01','-1','+1','1x','9223372036854775808','9'*20):
   for cmd in ('install','rollback','activate','quarantine'):
    args=(cmd,g)+ (('.pz-stage-'+'0'*32,) if cmd in ('activate','quarantine') else ())
    expected(p,'payload generation rejected '+cmd+' '+repr(g),args)
   expected(p,'restore expected generation '+repr(g),('restore',g,'.pz-kl-q-'+'0'*32+'-0'))
  for v in ('','.','..','../x','/tmp/x','.pz-stage-'+'A'*32,'.pz-stage-'+'g'*32,'.pz-stage-'+'a'*33):
   expected(p,'activation malformed name '+repr(v),('activate',0,v))
   expected(p,'quarantine malformed name '+repr(v),('quarantine',0,v))
   expected(p,'restore malformed name '+repr(v),('restore',0,v))
  # Exact deterministic lifecycle and filesystem semantic parity on separate private namespaces.
  def workflow(p,call):
   a=make_stage(p,1);b=make_stage(p,2);c=make_stage(p,3);n=c.name;q=target(n,2);outputs=[]
   (p/'foreign').write_bytes(b'KEEP')
   def run(args,check=lambda r:True,mutate=True):
    before=snap(p);r=call(p,args);assert check(r),(args,r)
    if not mutate:assert snap(p)==before,(args,p)
    outputs.append(result(r))
   run(('activate',0,a.name),lambda r:r.returncode==0)
   run(('activate',1,b.name),lambda r:r.returncode==0)
   run(('status',),lambda r:json.loads(r.stdout)['generation']==2,False)
   run(('inventory',),lambda r:DM.decode(r.stdout)['flags']==3,False)
   run(('quarantine',2,b.name),lambda r:r.returncode==1,False)
   run(('quarantine',2,n),lambda r:r.stdout==('QUARANTINED '+q+'\n').encode())
   run(('inspect-quarantine',2,n),lambda r:r.stdout==('OBSERVED '+q+'\n').encode(),False)
   run(('inventory',),lambda r:any(x['name']==q and x['role']==6 for x in DM.decode(r.stdout)['records']),False)
   run(('inspect-restore',q),lambda r:r.stdout==('RETAINED '+q+'\n').encode(),False)
   run(('restore',2,q),lambda r:r.stdout==('RESTORED '+n+'\n').encode())
   run(('inspect-restore',q),lambda r:r.stdout==('OBSERVED_STAGE '+n+'\n').encode(),False)
   run(('rollback',2),lambda r:json.loads(r.stdout)==dict(current=a.name,generation=3,previous=None))
   (p/'.pz-active.pending').write_bytes(b'incomplete');(p/'.pz-active.pending').chmod(0o600)
   run(('recover-state',),lambda r:r.returncode==0 and not (p/'.pz-active.pending').exists())
   run(('recover-install',),lambda r:r.stdout==b'CLEAN\n',False)
   run(('inventory',),lambda r:DM.decode(r.stdout)['generation']==3,False)
   return outputs,normalized(p)
  ref=workflow(parent(),direct)
  for e in exes:assert workflow(parent(),lambda p,args:invoke(p,args,e))==ref,e
  ok('complete deterministic activate/status/quarantine/restore/rollback/recover/inventory workflow')
  # Real signed install first/replacement, randomized identity checked independently.
  for e in [None,*exes]:
   p=parent();call=direct if e is None else lambda p,args,data=b'':invoke(p,args,e,data=data)
   old=None
   for g in range(2):
    r=call(p,('install',g),KJ.PACK);old=KJ.check_reply(p,r,g+1,old)
    r=call(p,('inventory',));d=DM.decode(r.stdout);assert d['generation']==g+1 and d['current']==old and not d['flags']&4
   before=snap(p);r=call(p,('install',0),KJ.PACK);assert r.returncode==1 and not r.stdout and snap(p)==before
  ok('actual signed installs and journal/active inventory, stale generation refusal')
  for e in [None,*exes]:
   p=parent();call=direct if e is None else lambda p,args,data=b'':invoke(p,args,e,data=data)
   r=call(p,('install',0),b'bad signed record');assert result(r)==(1,b'',b'') and not (p/'.pz-active').exists()
   r=call(p,('recover-install',));assert r.returncode==0 and r.stdout.startswith(b'RECOVERED UNIDENTIFIED ') and not (p/'.pz-kj-install').exists()
  ok('signed input rejection and explicit journal recovery')
  # Binary report/diagnostics on malformed state and recognized ambiguity.
  p=parent();s=make_stage(p,1);(p/'.pz-active').write_bytes(b'garbage');(p/'.pz-active').chmod(0o600)
  expected(p,'invalid current status stderr parity',('status',));expected(p,'invalid state inventory bytes',('inventory',));expected(p,'invalid state recovery refusal',('recover-state',))
  (p/'.pz-active').unlink();(p/'.pz-unknown').touch()
  expected(p,'unknown reserved inventory parity',('inventory',));expected(p,'quarantine ambiguity refusal',('quarantine',0,s.name))
  # Authority and cwd isolation. FD3 not caller path, arbitrary cwd not touched.
  p=parent();fd=os.open(p,os.O_PATH|os.O_DIRECTORY)
  try:
   for e in exes:
    r=invoke(p,('status',),e,fd);assert result(r)==(0,b'{"current":null,"generation":0,"previous":null}\n',b'')
  finally:os.close(fd)
  ok('FD3 O_PATH status adapter','native + C O0 + C O3')
  with tempfile.TemporaryFile() as f:bad(p,'FD3 regular file',('inventory',),f.fileno())
  p.chmod(0o755);bad(p,'FD3 wrong mode',('inventory',));p.chmod(0o700)
  link=base/'link';link.symlink_to(p);fd=os.open(link,os.O_PATH|os.O_NOFOLLOW)
  try:bad(p,'FD3 symlink descriptor',('status',),fd)
  finally:os.close(fd)
  for e in exes:
   r=sp.run([e,'inventory'],capture_output=True,close_fds=True);assert result(r)==(1,b'',b'')
  ok('missing FD3 refusal','native + C O0 + C O3')
  p=parent();fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX)
  try:expected(p,'inventory lock contention exact propagation',('inventory',))
  finally:os.close(fd)
  # Output failure and exact mutation outcome: pinned child controls acknowledgement, not wrapper.
  for e in exes:
   p=parent();s=make_stage(p,1);n=s.name;before=snap(p)
   with open('/dev/full','wb') as f:r=invoke(p,('quarantine',0,n),e,stdout=f)
   assert r.returncode==1 and not r.stderr and (p/target(n,0)).is_dir() and not s.exists()
   assert snap(p)[target(n,0)][2]==before[n][2]
  ok('failed acknowledgement propagates after quarantine rename','native + C O0 + C O3')
  # Native probe holds before exec; compare sealed memfd bytes for every exact dispatch.
  probe=base/'sealed-probe';probe.write_bytes(layout('sealed'));probe.chmod(0o755)
  for cmd,n,k,leading in COMMANDS:
   p=parent();args=[cmd]+['0']*n
   fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
   try:
    try:os.fstat(3)
    except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
    extra=os.open('/dev/null',os.O_RDONLY);os.dup2(extra,200)
    def pre():os.dup2(fd,3,inheritable=True)
    c=sp.Popen([probe,*args],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3,200}),preexec_fn=pre)
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
     pid,st=os.waitpid(c.pid,os.WNOHANG|os.WUNTRACED)
     if pid:assert os.WIFSTOPPED(st),(cmd,st);break
     time.sleep(.002)
    else:c.kill();c.wait();raise AssertionError('probe timeout')
    proc=pathlib.Path('/proc')/str(c.pid);assert not (proc/'fd/200').exists()
    mem=proc/'fd/4';expected_bytes=(ROOT/PINS[k][0]).read_bytes()
    assert mem.read_bytes()==expected_bytes
    m=os.open(mem,os.O_RDONLY)
    try:assert fcntl.fcntl(m,1034)==0x3f
    finally:os.close(m)
    flags=int(next(x.split()[1] for x in (proc/'fdinfo/4').read_text().splitlines() if x.startswith('flags:')),8);assert flags&os.O_CLOEXEC
    # For install, continue and observe same PID executing pinned image with empty environment.
    if cmd=='install':
     c.send_signal(signal.SIGCONT);deadline=time.monotonic()+8
     while time.monotonic()<deadline:
      try:
       if (proc/'exe').read_bytes()==expected_bytes:break
      except OSError:pass
      time.sleep(.002)
     else:c.kill();c.wait();raise AssertionError('exec replacement not observed')
     assert (proc/'environ').read_bytes()==b''
     outb,err=c.communicate(KJ.PACK,timeout=25);assert c.returncode==0 and not err and outb.startswith(b'STAGED ')
    else:c.kill();c.communicate(timeout=10)
    ok('sealed exact image, CLOEXEC, FD closure '+cmd,'native probe')
   finally:
    os.close(extra);os.close(200);os.close(fd)
    if dummy is not None:os.close(dummy)
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','result','implementations'));w.writerows(rows)
 print(len(rows),'unified lifecycle checks passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
