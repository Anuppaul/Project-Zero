"""Native/C parity, proof of exact retained namespace and interruption boundaries."""
import csv,fcntl,importlib.util,os,pathlib,shutil,signal,stat,subprocess as sp,sys,tempfile,time
from layout import R,ROOT,fixture,layout
# Reuse prior external test fixtures without replacing the KL layout module.
sys.path.insert(0,str(ROOT/'r23kk'))
spec=importlib.util.spec_from_file_location('kk_test',ROOT/'r23kk/test.py');old=sys.modules.pop('layout')
ls=importlib.util.spec_from_file_location('layout',ROOT/'r23kk/layout.py');kk=importlib.util.module_from_spec(ls);ls.loader.exec_module(kk);sys.modules['layout']=kk
K=importlib.util.module_from_spec(spec);spec.loader.exec_module(K);sys.modules['layout']=old;sys.path.pop(0)
make_stage,make_journal,write_state,snap,KJ=K.make_stage,K.make_journal,K.write_state,K.snap,K.KJ
N=R/'quarantine-native';DIRS,FILES=fixture()
def target(name,g):return '.pz-kl-q-'+name[10:]+'-'+str(g)
def invoke(p,args,exe=N,fd=None,stdout=sp.PIPE):
 return KJ.K.invoke(p,args=list(map(str,args)),data=b'',exe=exe,fd=fd,stdout=stdout)
def unchanged(p,before):assert snap(p)==before
def moved(p,before,name,g):
 q=target(name,g);after=snap(p)
 expected={(q+k[len(name):] if k==name or k.startswith(name+'/') else k):v for k,v in before.items()}
 assert after==expected,(set(after)^set(expected),[(k,after[k],v) for k,v in expected.items() if k in after and after[k]!=v][:1])
 # Directory inode and all children unchanged, exact stage fixture independently verified.
 KJ.K.inspect(p/q)
def ack(name,g):return ('QUARANTINED '+target(name,g)+'\n').encode()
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
def main(out,baseline):
 rows=[];exes=[N,baseline/'quarantine-c-O0',baseline/'quarantine-c-O3']
 def ok(label,impl='native + C O0 + C O3'):rows.append((label,'pass',impl))
 def reject(p,label,args,fd=None):
  before=snap(p)
  for e in exes:
   r=invoke(p,args,e,fd);assert (r.returncode,r.stdout,r.stderr)==(1,b'',b''),(label,e,r)
   unchanged(p,before)
  ok(label)
 def observe(p,label,args,want):
  before=snap(p)
  for e in exes:
   r=invoke(p,args,e);assert (r.returncode,r.stdout,r.stderr)==(0,want,b''),(label,e,r);unchanged(p,before)
  ok(label)
 with tempfile.TemporaryDirectory() as d:
  base=pathlib.Path(d);seq=0
  def parent():
   nonlocal seq;seq+=1;p=base/str(seq);p.mkdir(mode=0o700);return p
  # Matched independent namespaces; preserve inode, all bytes, unrelated stage and receipts.
  for gen in (0,1,5,9223372036854775807):
   for e in exes:
    p=parent();s=make_stage(p,1);other=make_stage(p,2);name=s.name;(p/'sentinel').write_bytes(b'keep')
    if gen:
     prev=make_stage(p,3);write_state(p,gen,other.name,prev.name if gen>=2 else None)
     make_journal(p,3,11,min(gen-1,9223372036854775806),other.name);make_journal(p,4,12,0,prev.name)
    before=snap(p);r=invoke(p,(gen,name),e);assert (r.returncode,r.stdout,r.stderr)==(0,ack(name,gen),b''),(gen,e,r);moved(p,before,name,gen)
    r=invoke(p,('inspect',gen,name),e);assert (r.returncode,r.stdout,r.stderr)==(0,('OBSERVED '+target(name,gen)+'\n').encode(),b'')
    before2=snap(p);r=invoke(p,(gen,name),e);assert (r.returncode,r.stdout,r.stderr)==(1,b'',b'');unchanged(p,before2)
   ok('healthy generation '+str(gen)+' and observation/retry')
  # Existing retained valid unrelated quarantine does not prevent another explicit quarantine.
  for e in exes:
   p=parent();a=make_stage(p,1);b=make_stage(p,2);name=a.name
   assert invoke(p,(0,name),e).returncode==0
   before=snap(p);r=invoke(p,(0,b.name),e);assert r.returncode==0;moved(p,before,b.name,0)
  ok('two distinct explicit quarantines, prior evidence retained')
  p=parent();a=make_stage(p,1);b=make_stage(p,2);c=make_stage(p,3);name=c.name;write_state(p,2,a.name,b.name)
  reject(p,'current protected',(2,a.name));reject(p,'previous protected',(2,b.name))
  observe(p,'source observation',('inspect',2,name),('SOURCE '+name+'\n').encode())
  for g in ('0','1','3','00','02','-1','+2','2x','','9223372036854775808','18446744073709551615','2'*32):reject(p,'stale or invalid generation '+repr(g),(g,name))
  for n in ('','.','..','../'+name,name+'/',name.upper(),name[:-1],name+'a','.pz-stage-'+'x'*32,'/tmp/'+name):reject(p,'invalid name '+repr(n),(2,n))
  for args in ((),(2,),('inspect',2),('quarantine',2,name),(2,name,'extra')):reject(p,'invalid argc '+repr(args),args)
  j=make_journal(p,3,1,0,name);reject(p,'done receipt protected',(2,name));shutil.rmtree(j)
  j=make_journal(p,4,2,1,name);reject(p,'recovered receipt protected',(2,name));shutil.rmtree(j)
  j=make_journal(p,2,3,2,name);reject(p,'live journal protected',(2,name));shutil.rmtree(j)
  j=make_journal(p,2,3,2,None);reject(p,'live no receipt protected',(2,name));shutil.rmtree(j)
  j=make_journal(p,4,4,1,None);reject(p,'retired unidentified protected',(2,name));shutil.rmtree(j)
  j=make_journal(p,3,5,1,'.pz-stage-'+'f'*32);reject(p,'missing receipt stage',(2,name));shutil.rmtree(j)
  j=make_journal(p,3,6,1,a.name);m=j/'.pz-kj-intent';orig=m.read_bytes()
  for pos in (0,8,16,24,32,63):
   x=bytearray(orig);x[pos]^=255;m.write_bytes(x);reject(p,'invalid retained marker '+str(pos),(2,name));m.write_bytes(orig)
  sf=j/'.pz-kj-staged';orig=sf.read_bytes()
  for v in [b'',orig[:-1],orig+b'X',orig.upper()]:
   sf.write_bytes(v);reject(p,'malformed retained receipt '+repr(v[:8])+str(len(v)),(2,name))
  sf.write_bytes(orig);ren=j.with_name('.pz-kj-done-'+'f'*32);j.rename(ren);reject(p,'retired nonce mismatch',(2,name));ren.rename(j)
  fd=os.open(j,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX);reject(p,'busy retained receipt',(2,name));os.close(fd);shutil.rmtree(j)
  for residue in ['.pz-active.pending','.pz-ki-work','.pz-ki-retired-'+'0'*32,'.pz-ki-quarantine-'+'a'*32,'.pz-unknown','.pz-stage-'+'x'*32,'.pz-kl-q-'+'a'*32+'-00','.pz-kl-q-'+'a'*32+'-9223372036854775808']:
   f=p/residue;f.touch();reject(p,'residue '+residue,(2,name));f.unlink()
  f=p/target(name,2);f.write_bytes(b'collision');reject(p,'destination collision existing file',(2,name));f.unlink()
  q=make_stage(p,4);q.rename(p/target(q.name,3));reject(p,'future generation retained evidence',(2,name));shutil.rmtree(p/target(q.name,3))
  duplicate=make_stage(p,4);q=p/target(name,1);duplicate.rename(q);reject(p,'duplicate nonce old generation',(2,name));shutil.rmtree(q)
  f=p/'.pz-active';value=f.read_bytes()
  for data in (b'',b' garbage',value+b'\n',value.replace(b'2,',b'1,'),value.replace(b'2,',b'02,'),value.replace(b'2,',b'9223372036854775808,')):
   f.write_bytes(data);reject(p,'malformed active '+str(len(data)),(2,name))
  f.write_bytes(value);f.chmod(0o644);reject(p,'active mode',(2,name));f.chmod(0o600)
  f.rename(p/'state-target');f.symlink_to(p/'state-target');reject(p,'active symlink',(2,name));f.unlink();(p/'state-target').rename(f)
  b.rename(p/'missing');reject(p,'missing previous',(2,name));(p/'missing').rename(b)
  a.rename(p/'missing');reject(p,'missing current',(2,name));(p/'missing').rename(a)
  # All 33 files exact content/size/mode and all directories required; malformed unrelated stage blocks.
  p=parent();s=make_stage(p,1);name=s.name
  for path,(data,mode) in FILES.items():
   f=s/path
   if data:
    x=bytearray(data);x[len(x)//2]^=1;f.write_bytes(x);reject(p,'candidate content '+path,(0,name));f.write_bytes(data)
   f.write_bytes(data+b'X');reject(p,'candidate size '+path,(0,name));f.write_bytes(data)
   f.chmod(0o600 if mode!=0o600 else 0o644);reject(p,'candidate mode '+path,(0,name));f.chmod(mode)
   f.unlink();reject(p,'candidate missing '+path,(0,name));f.write_bytes(data);f.chmod(mode)
  for path in DIRS:
   f=s/path;f.chmod(0o755);reject(p,'directory mode '+path,(0,name));f.chmod(0o700)
   (f/'extra').write_bytes(b'extra');reject(p,'directory extra '+path,(0,name));(f/'extra').unlink()
  f=s/next(iter(FILES));os.link(f,p/'linked');reject(p,'candidate hardlink',(0,name));(p/'linked').unlink()
  f.rename(p/'file');f.symlink_to(p/'file');reject(p,'candidate symlink',(0,name));f.unlink();(p/'file').rename(f)
  f.rename(p/'file');os.mkfifo(f);reject(p,'candidate FIFO',(0,name));f.unlink();(p/'file').rename(f)
  b=make_stage(p,2);(b/'extra').touch();reject(p,'unrelated invalid stage conservative',(0,name));shutil.rmtree(b)
  s.rename(p/'moved');s.symlink_to(p/'moved');reject(p,'stage symlink',(0,name));s.unlink();(p/'moved').rename(s)
  bad=make_stage(p,2);bad.rename(p/target(bad.name,0));(p/target(bad.name,0)/'extra').touch();reject(p,'invalid earlier quarantine',(0,name));shutil.rmtree(p/target(bad.name,0))
  # inspect distinguishes source/target, refuses both, neither and corrupted dest.
  p=parent();s=make_stage(p,1);name=s.name;b=make_stage(p,2);q=p/target(name,0);b.rename(q)
  reject(p,'inspect source + dest ambiguous',('inspect',0,name));shutil.rmtree(s)
  observe(p,'inspect exact retained evidence',('inspect',0,name),('OBSERVED '+q.name+'\n').encode())
  (q/'extra').touch();reject(p,'inspect wrong destination integrity',('inspect',0,name));shutil.rmtree(q);reject(p,'inspect neither',('inspect',0,name))
  # Bounds include ordinary names; wrong mode and lock authority.
  p=parent();s=make_stage(p,1);name=s.name
  for i in range(256):(p/str(i)).touch()
  reject(p,'entry bound 257',(0,name));(p/'255').unlink()
  for e in exes:
   r=invoke(p,('inspect',0,name),e);assert r.returncode==0
  ok('inspect bounded direct target (no enumerator)')
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_SH);reject(p,'parent shared lock',(0,name));os.close(fd)
  p.chmod(0o755);reject(p,'parent wrong mode',(0,name));p.chmod(0o700)
  with tempfile.TemporaryFile() as f:reject(p,'regular fd3',(0,name),fd=f.fileno())
  for e in exes:
   p=parent();s=make_stage(p,1);fd=os.open(p,os.O_PATH|os.O_DIRECTORY)
   try:before=snap(p);r=invoke(p,(0,s.name),e,fd);assert r.returncode==0;moved(p,before,s.name,0)
   finally:os.close(fd)
  ok('O_PATH explicit parent')
  for e in exes:
   p=parent();s=make_stage(p,1)
   for i in range(255):(p/str(i)).touch()
   before=snap(p);r=invoke(p,(0,s.name),e);assert r.returncode==0;moved(p,before,s.name,0)
  ok('256 entry mutation succeeds')
  # Real KJ installs and rollback with exact receipts and real KI orphan stage.
  p=parent();names=[]
  for gen in range(3):
   r=KJ.invoke(p,('install',str(gen)));assert r.returncode==0;names.append(r.stdout.splitlines()[0][7:].decode())
  for i,n in enumerate(names):reject(p,'real KJ stage protected '+str(i),(3,n))
  r=sp.run([KJ.KD,p,'rollback','3'],capture_output=True);assert r.returncode==0
  for i,n in enumerate(names):reject(p,'real retained receipt after rollback '+str(i),(4,n))
  r=KJ.K.invoke(p);orphan=KJ.K.good(r,p)
  before=snap(p);r=invoke(p,(4,orphan.name));assert r.returncode==0;moved(p,before,orphan.name,4);ok('actual KI orphan, real KJ/KD protected', 'native')
  # Native-only real interruption at each exact syscall boundary, lock checked alongside.
  probes={}
  for phase in ('before-rename','after-rename','after-sync','fail-sync'):
   exe=base/('probe-'+phase);exe.write_bytes(layout(phase));exe.chmod(0o755);probes[phase]=exe
  for phase in ('before-rename','after-rename','after-sync'):
   p=parent();s=make_stage(p,1);name=s.name;before=snap(p);c=stopped(p,probes[phase],(0,name))
   reject(p,'locked while '+phase,('inspect',0,name))
   rc,o=finish(c);assert rc==-signal.SIGKILL and not o
   if phase=='before-rename':unchanged(p,before);want=('SOURCE '+name+'\n').encode()
   else:moved(p,before,name,0);want=('OBSERVED '+target(name,0)+'\n').encode()
   observe(p,'actual kill '+phase,('inspect',0,name),want)
  # True kernel no-replace race with deliberately injected colliding path.
  p=parent();s=make_stage(p,1);name=s.name;c=stopped(p,probes['before-rename'],(0,name))
  q=p/target(name,0);q.write_bytes(b'KEEP COLLISION');before=snap(p);rc,o=finish(c,False)
  assert rc==1 and not o;unchanged(p,before);ok('actual no-replace collision after preflight','native')
  p=parent();s=make_stage(p,1);name=s.name;before=snap(p);r=invoke(p,(0,name),probes['fail-sync']);assert r.returncode==1 and not r.stdout;moved(p,before,name,0)
  observe(p,'injected fsync EBADF, observed retained stage',('inspect',0,name),('OBSERVED '+target(name,0)+'\n').encode())
  # Actual acknowledgement /dev/full on all 3. Stage must stay at destination.
  for e in exes:
   p=parent();s=make_stage(p,1);name=s.name;before=snap(p)
   with open('/dev/full','wb') as f:r=invoke(p,(0,name),e,stdout=f)
   assert r.returncode==1 and not r.stderr;moved(p,before,name,0)
   r=invoke(p,('inspect',0,name),e);assert r.returncode==0 and r.stdout.startswith(b'OBSERVED ')
  ok('ack failure retains destination on all three')
  for e in exes:
   p=parent();s=make_stage(p,1);name=s.name;before=snap(p);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
   try:
    try:os.fstat(3)
    except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
    rd,wr=os.pipe();os.close(rd)
    try:
     c=sp.run([e,'0',name],stdin=sp.DEVNULL,stdout=wr,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True),timeout=15)
     assert c.returncode==1 and not c.stderr;moved(p,before,name,0)
    finally:os.close(wr)
   finally:
    os.close(fd)
    if dummy is not None:os.close(dummy)
  ok('closed reader EPIPE retains destination on all three')
  # Live KJ holder with a real stopped transaction must block stage quarantine.
  p=parent();s=make_stage(p,1);exe=base/'kj-stage';exe.write_bytes(K.kjl.layout('stage'));exe.chmod(0o755)
  c,f=KJ.stopped(p,exe);reject(p,'actual live KJ stage transfer pending receipt',(0,s.name));KJ.finish(c,f);reject(p,'actual killed KJ unresolved journal',(0,s.name));assert KJ.recover(p).returncode==0;reject(p,'actual recovered unidentified journal',(0,s.name))
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','result','implementations'));w.writerows(rows)
 print(len(rows),'guarded quarantine cases passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
