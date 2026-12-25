"""External functional and real process interruption tests."""
import csv,fcntl,hashlib,importlib.util,json,os,pathlib,re,shutil,signal,stat,struct,subprocess as sp,tempfile,time
from layout import layout
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('ki_test',ROOT/'r23kv/test.py');K=importlib.util.module_from_spec(spec);spec.loader.exec_module(K)
N=R/'install-native';KD=ROOT/'r23kw/lifecycle-native';J='.pz-kj-install';M='.pz-kj-intent';S='.pz-kj-staged'
PACK=K.PACK
def invoke(p,args=('install','0'),data=PACK,exe=N,stdout=sp.PIPE,pre=None,root=None,fd=None):
 return K.invoke(p,data=data,exe=exe,args=list(args),stdout=stdout,pre=pre,root=root,fd=fd)
def status(p):
 r=sp.run([KD,p,'status'],capture_output=True,timeout=12);assert r.returncode==0,r;return json.loads(r.stdout)
def recover(p):return invoke(p,('recover',),b'')
def check_reply(p,r,gen,previous=None):
 assert r.returncode==0 and not r.stderr,r
 first,last=r.stdout.splitlines();assert first.startswith(b'STAGED ') and last.startswith(b'ACTIVE ')
 name=first[7:].decode();assert K.NAME.fullmatch(first[7:]+b'\n');K.inspect(p/name)
 state=json.loads(last[7:]);assert state=={'current':name,'generation':gen,'previous':previous}==status(p)
 assert not (p/J).exists();return name
def refused(r,staged=False):
 assert r.returncode==1 and not r.stderr,r
 assert (r.stdout.startswith(b'STAGED ') and len(r.stdout)==50) if staged else not r.stdout,r
def marker(p):
 j=p/J;b=(j/M).read_bytes();s=p.stat();t=j.stat()
 assert struct.unpack('<8sQQQQ16sQ',b)[:5]==(b'PZKJ001\0',s.st_dev,s.st_ino,t.st_dev,t.st_ino)
 assert stat.S_IMODE((j/M).stat().st_mode)==0o600;return b
def stopped(p,exe,gen=0):
 # fd3 inherited exactly as KI test adapter. Real native SIGSTOP probe.
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  f=tempfile.TemporaryFile();f.write(PACK);f.seek(0)
  child=sp.Popen([exe,'install',str(gen)],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
  end=time.monotonic()+12
  while time.monotonic()<end:
   pid,st=os.waitpid(child.pid,os.WUNTRACED|os.WNOHANG)
   if pid:
    assert os.WIFSTOPPED(st),(exe,st,child.stdout.read(),child.stderr.read())
    return child,f
   time.sleep(.002)
  child.kill();child.wait();f.close();raise AssertionError('probe timeout')
 finally:
  os.close(fd)
  if dummy is not None:os.close(dummy)
def finish(c,f,kill=True):
 c.send_signal(signal.SIGKILL if kill else signal.SIGCONT)
 out,err=c.communicate(timeout=15);f.close();assert not err;return c.returncode,out
def main(dest=R/'run/cases.csv'):
 rows=[]
 def ok(label):rows.append((label,'pass'))
 with tempfile.TemporaryDirectory() as d:
  base=pathlib.Path(d)
  def parent(label):
   p=base/label;p.mkdir(mode=0o700);return p
  p=parent('success');(p/'sentinel').write_bytes(b'untouched');prev=None
  for n in range(1,5):
   prev=check_reply(p,invoke(p,('install',str(n-1))),n,prev)
   done=list(p.glob('.pz-kj-done-*'));assert len(done)==n
   j=next(x for x in done if (x/S).read_text().strip()==prev)
   b=(j/M).read_bytes();assert j.name.endswith(b[40:56].hex()) and struct.unpack_from('<Q',b,56)[0]==n-1
   ok('install replacement '+str(n))
  assert (p/'sentinel').read_bytes()==b'untouched';ok('sentinel preserved')
  snap=K.tree(p)
  for arg in ['0','1','3','5','00','01','-1','+4','4x','','9223372036854775807','18446744073709551616']:
   refused(invoke(p,('install',arg)));assert K.tree(p)==snap;ok('stale or malformed '+repr(arg))
  for args in [(),('install',),('recover','extra'),('unknown',),('install','4','extra'),('instal','4')]:
   refused(invoke(p,args));assert K.tree(p)==snap;ok('argument '+repr(args))
  assert recover(p).stdout==b'CLEAN\n';assert K.tree(p)==snap;ok('clean recovery unchanged')
  for i in [0,48,192,255,256,10372,51384,56261,len(PACK)-1,-1,-2]:
   q=parent('invalid-'+str(i));data=PACK[:i]+bytes([PACK[i]^1])+PACK[i+1:] if i>=0 else (b'' if i==-1 else PACK[:-1])
   refused(invoke(q,data=data));marker(q);assert status(q)['generation']==0
   refused(invoke(q));r=recover(q);assert r.returncode==0 and r.stdout.startswith(b'RECOVERED UNIDENTIFIED ');assert status(q)['generation']==0
   assert len(list(q.glob('.pz-ki-quarantine-*')))==1;ok('signed input refusal '+str(i))
  # /dev/full fails STAGED ack after synced receipt, before activation.
  p=parent('full')
  with open('/dev/full','wb') as f:refused(invoke(p,stdout=f))
  assert (p/J/S).is_file() and status(p)['generation']==0
  r=recover(p);assert r.returncode==0 and r.stdout.startswith(b'RECOVERED NOT_CURRENT ');assert status(p)['generation']==0;ok('staged ack failed no promotion')
  for phase in ['journal-created','intent','stage','receipt','staged-ack','active','retired']:
   exe=base/('probe-'+phase);exe.write_bytes(layout(phase));exe.chmod(0o755)
   for initial in [0,1]:
    p=parent(phase+str(initial))
    if initial:check_reply(p,invoke(p),1)
    c,f=stopped(p,exe,initial);refused(invoke(p,('install',str(initial))))
    before=status(p);rc,out=finish(c,f);assert rc==-signal.SIGKILL
    r=recover(p)
    if phase=='journal-created':
     assert r.returncode==1 and (p/J).is_dir()
    elif phase=='retired':
     assert r.returncode==0 and r.stdout==b'CLEAN\n'
    else:
     expected=b'ACTIVE ' if phase=='active' else b'NOT_CURRENT ' if phase in ('receipt','staged-ack') else b'UNIDENTIFIED '
     assert r.returncode==0 and r.stdout.startswith(b'RECOVERED '+expected),r
    assert status(p)==before
    assert before['generation']==initial+int(phase in ('active','retired'))
    ok('SIGKILL '+phase+' generation '+str(initial))
  # Real intervening KW activation after staged acknowledgement.
  p=parent('cas');old=check_reply(p,invoke(p),1)
  c,f=stopped(p,base/'probe-staged-ack',1)
  competing=K.good(K.invoke(p),p)
  a=sp.run([KD,p,'activate','1',competing.name],capture_output=True);assert a.returncode==0,a
  rc,out=finish(c,f,False);assert rc==1 and out.startswith(b'STAGED ') and len(out)==50
  assert status(p)['current']==competing.name
  r=recover(p);assert r.returncode==0 and r.stdout.startswith(b'RECOVERED NOT_CURRENT ');assert status(p)['current']==competing.name;ok('intervening CAS refusal preserves concurrent active')
  # Candidate independently reverified by KW after receipt.
  p=parent('tamper-stage');c,f=stopped(p,base/'probe-staged-ack')
  candidate=p/(p/J/S).read_text().strip();file=next(x for x in candidate.rglob('*') if x.is_file())
  file.write_bytes(file.read_bytes()+b'X');rc,out=finish(c,f,False);assert rc==1 and len(out)==50
  assert status(p)['generation']==0;r=recover(p);assert r.returncode==0 and r.stdout.startswith(b'RECOVERED NOT_CURRENT ');ok('KW independent verification refuses tampered staged file')
  # Journal lock excludes an active recovery and preserves the namespace.
  p=parent('locked');c,f=stopped(p,base/'probe-intent');snap=K.tree(p);refused(recover(p));assert K.tree(p)==snap;finish(c,f);assert recover(p).returncode==0;ok('live journal lock')
  for mutation in ['magic','parent-dev','parent-ino','journal-dev','journal-ino','expected','marker-size','marker-hardlink','marker-symlink','marker-mode','journal-mode','receipt-size','receipt-name','receipt-mode','receipt-hardlink','receipt-symlink','collision','unknown']:
   p=parent('mutation-'+mutation);c,f=stopped(p,base/'probe-receipt');finish(c,f);b=marker(p);j=p/J;m=j/M;s=j/S
   offsets={'magic':0,'parent-dev':8,'parent-ino':16,'journal-dev':24,'journal-ino':32,'expected':63}
   if mutation in offsets:
    x=offsets[mutation];m.write_bytes(b[:x]+bytes([b[x]^255])+b[x+1:])
   elif mutation=='marker-size':m.write_bytes(b[:-1])
   elif mutation=='marker-hardlink':os.link(m,p/'link')
   elif mutation=='marker-symlink':m.rename(p/'target');m.symlink_to(p/'target')
   elif mutation=='marker-mode':m.chmod(0o644)
   elif mutation=='journal-mode':j.chmod(0o755)
   elif mutation=='receipt-size':s.write_bytes(b'')
   elif mutation=='receipt-name':s.write_bytes(b'X'+s.read_bytes()[1:])
   elif mutation=='receipt-mode':s.chmod(0o644)
   elif mutation=='receipt-hardlink':os.link(s,p/'link')
   elif mutation=='receipt-symlink':s.rename(p/'target');s.symlink_to(p/'target')
   elif mutation=='collision':(p/('.pz-kj-recovered-'+b[40:56].hex())).mkdir()
   elif mutation=='unknown':(j/'unknown').write_bytes(b'preserve')
   snap=K.tree(p);r=recover(p)
   if mutation=='unknown':
    assert r.returncode==0 and (p/('.pz-kj-recovered-'+b[40:56].hex())/'unknown').read_bytes()==b'preserve'
   else:
    refused(r);assert K.tree(p)==snap
   assert status(p)['generation']==0;ok('journal '+mutation)
  p=parent('symlink');(p/J).symlink_to(base/'success');snap=K.tree(p);refused(invoke(p));refused(recover(p));assert K.tree(p)==snap;ok('journal symlink refused')
  p=parent('wrong-mode');p.chmod(0o755);refused(invoke(p));refused(recover(p));ok('wrong parent mode')
  # Fault-only literal-byte probes inject EBADF at intended sync boundaries.
  for phase in ('fail-intent-sync','fail-receipt-sync','fail-retire-sync'):
   p=parent(phase);exe=base/('probe-'+phase);exe.write_bytes(layout(phase));exe.chmod(0o755)
   r=invoke(p,exe=exe);refused(r,staged=phase=='fail-retire-sync')
   assert status(p)['generation']==int(phase=='fail-retire-sync')
   r=recover(p);assert r.returncode==0
   assert r.stdout.startswith({'fail-intent-sync':b'RECOVERED UNIDENTIFIED ','fail-receipt-sync':b'RECOVERED NOT_CURRENT ','fail-retire-sync':b'CLEAN\n'}[phase])
   ok('fsync refusal '+phase)
  # Independent launched consumer and rollback after two KX installs.
  import runpy
  T=runpy.run_path(str(ROOT/'r21c/test.py'));rec,image=T['rec'],T['image']
  p=parent('consumer');data=parent('consumer-data');a=check_reply(p,invoke(p),1);b=check_reply(p,invoke(p,('install','1')),2,a)
  jc=ROOT/'r23jc-abs/launch-active';records=[]
  def launch(g,n,op,inp=b'',want=b''):
   r=sp.run([jc,p,str(g),n,'store-'+op,data],input=inp,capture_output=True,timeout=15)
   assert (r.returncode,r.stdout,r.stderr)==(0,want,b''),r
   ok('independent consumer '+op+' '+str(g))
  for g,n in ((1,a),(2,b)):
   # Generation 1 no longer active; first consumer commit must use generation 2.
   if g==1:continue
   records.append(rec(1,{1:b'KX consumer retained'}));launch(g,n,'commit',records[-1]);launch(g,n,'snapshot',want=image(records))
  r=sp.run([KD,p,'rollback','2'],capture_output=True);assert r.returncode==0 and status(p)=={'current':a,'generation':3,'previous':None};ok('independent KW rollback')
  launch(3,a,'check');launch(3,a,'snapshot',want=image(records));K.inspect(p/a);K.inspect(p/b);ok('rollback preserves both exact stages and data')
  p=parent('retired-ack');c,f=stopped(p,base/'probe-staged-ack');c.stdout.close();c.send_signal(signal.SIGCONT);assert c.wait(timeout=15)==1;assert not c.stderr.read();f.close();assert status(p)['generation']==1;assert recover(p).stdout==b'CLEAN\n';ok('active ack broken pipe state committed')
 with dest.open('w',newline='') as f: w=csv.writer(f);w.writerow(['case','result']);w.writerows(rows)
 print(len(rows),'functional/interruption checks passed')
if __name__=='__main__':
 import sys
 main(pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'run/cases.csv')
