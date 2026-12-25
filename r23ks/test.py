"""External test runner: parity, sealed payload, isolated package-only deployment."""
import csv,fcntl,os,pathlib,random,shutil,signal,stat,struct,subprocess as sp,sys,tempfile,time
from layout import *
from pack import *
STAGE='.pz-kq-stage-1.0.0';DEST=KP.removesuffix('.tar.gz');SLOTS=tuple('.pz-kr-retained-'+str(i) for i in range(3));NATIVE=R/'deploy-native'
COMP=pinned('r23kp/dist/'+KP,'455838925bbe7f7b96d13e8ac15a618f622cc38992ce284ec20db4e358542dbc',146441)
def run(p,exe,args=(),data=b'',fd=None,stdout=sp.PIPE,pre=None,root=None,procfs=False):
 own=p is not None and fd is None;fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY) if own else fd;dummy=None
 try:
  if fd is not None:
   try:os.fstat(3)
   except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  def setup():
   if fd is not None:os.dup2(fd,3,inheritable=True)
   if pre:pre()
  cmd=[str(exe),*map(str,args)]
  if root is not None:cmd=(['/usr/bin/unshare','-Urmpf','--mount-proc='+str(root/'proc')] if procfs else ['/usr/bin/unshare','-Ur'])+['/usr/sbin/chroot',str(root),*cmd]
  return sp.run(cmd,input=data,stdout=stdout,stderr=sp.PIPE,pass_fds=tuple({fd,3}) if fd is not None else (),preexec_fn=setup,env={'PATH':'','LC_ALL':'C'},cwd=p or '/tmp',timeout=40)
 finally:
  if own:os.close(fd)
  if dummy is not None:os.close(dummy)
def check(r,want):assert (r.returncode,r.stdout,r.stderr)==(0 if want is not None else 1,want if want is not None else b'',b''),(r,want)
def snap(p):
 out={}
 for q in p.rglob('*'):
  s=q.lstat();m=stat.S_IFMT(s.st_mode);out[str(q.relative_to(p))]=(s.st_mode,s.st_uid,s.st_ino,s.st_nlink,s.st_mtime_ns,q.read_bytes() if m==stat.S_IFREG else os.readlink(q) if m==stat.S_IFLNK else None)
 return out
def records(b):
 assert len(b)==168 and b[:8]==MAGIC
 return [struct.unpack_from('<IIQQII',b,8+32*i) for i in range(5)]
def describe(b):return ''.join(n+' '+STATES[r[0]]+'\n' for n,r in zip(NAMES,records(b))).encode()
def guard(b,i):return b[16+32*i:32+32*i]
def fixture(states):
 return MAGIC+b''.join(struct.pack('<IIQQII',v,0,1+i,11+i,0o40700 if v in (1,2) else 0o100644,1000) if v else bytes(32) for i,v in enumerate(states))
def call_direct(p,cmd,data=b''):return run(p,ROOT/PINS[DISPATCH[cmd]][0],[cmd],data)
def stop_probe(p,e,cmd,data,at):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out:
   inp.write(data);inp.seek(0)
   c=sp.Popen([e,cmd],stdin=inp,stdout=out,stderr=sp.DEVNULL,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
   try:
    deadline=time.monotonic()+10;pid=0;st=0
    while time.monotonic()<deadline:
     pid,st=os.waitpid(c.pid,os.WUNTRACED|os.WNOHANG)
     if pid:break
     time.sleep(.005)
    assert pid and os.WIFSTOPPED(st),(cmd,st)
    resume=at(c.pid)
    if resume:c.send_signal(signal.SIGCONT)
    else:c.kill()
    code=c.wait(timeout=35);out.seek(0);return code,out.read()
   finally:
    if c.returncode is None:c.kill();c.wait(timeout=5)
 finally:
  os.close(fd)
  if dummy is not None:os.close(dummy)
def main(out,base):
 rows=[];exes=[NATIVE,base/'deploy-c-O0',base/'deploy-c-O3']
 def rec(label,impl='native + C O0 + C O3'):rows.append((label,'pass',impl))
 def parity(p,label,args,want,data=b'',fd=None):
  before=snap(p) if p else None
  for e in exes:
   check(run(p,e,args,data,fd=fd),want)
   if p:assert snap(p)==before
  rec(label)
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);p=t/'parent';p.mkdir(mode=0o700)
  parity(None,'version no FD3',['version'],VERSION)
  for args in ([],['unknown'],['Stage'],['stage','extra'],['version','extra'],['describe','extra'],['guard-retained-3'],['retain-00']):parity(p,'arity/selector '+repr(args),args,None)
  for cmd in DISPATCH:
   r=call_direct(p,cmd);want=r.stdout if r.returncode==0 else None
   assert r.returncode in (0,1) and not r.stderr;parity(p,'empty direct parity '+cmd,[cmd],want)
   parity(None,'authority absent '+cmd,[cmd],None)
  for flags in (os.O_RDONLY|os.O_DIRECTORY,os.O_PATH|os.O_DIRECTORY):
   fd=os.open(p,flags)
   try:parity(p,'directory FD '+str(flags),['inventory'],fixture([0]*5),fd=fd)
   finally:os.close(fd)
  p.chmod(0o755);parity(p,'wrong parent mode',['inventory'],None);p.chmod(0o700)
  fd=os.open('/dev/null',os.O_RDONLY)
  try:parity(p,'regular FD authority',['inspect'],None,fd=fd)
  finally:os.close(fd)
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);parity(p,'parent contention',['inventory'],None)
  finally:os.close(fd)
  # All status combinations deterministic paired consumers, exact record guard indices.
  for i in range(5):
   for state in range(4):
    states=[0]*5;states[i]=state;b=fixture(states)
    parity(None,f'describe record {i} state {state}',['describe'],describe(b),b)
    for cmd,idx in GUARDS.items():parity(None,f'{cmd} record {i} state {state}',[cmd],guard(b,idx) if idx==i and state in (1,2) else None,b)
  valid=fixture([1,3,2,1,2])
  for pos in range(8):
   b=bytearray(valid);b[pos]^=1;parity(None,'invalid magic '+str(pos),['describe'],None,bytes(b))
  for i in range(5):
   for field,value in ((0,4),(4,1)):
    b=bytearray(valid);struct.pack_into('<I',b,8+32*i+field,value)
    for cmd in ('describe',*GUARDS):parity(None,f'invalid record {i} field {field} {cmd}',[cmd],None,bytes(b))
   b=bytearray(fixture([0]*5));b[16+32*i]=1;parity(None,'invalid absent identity '+str(i),['describe'],None,bytes(b))
   b=bytearray(fixture([1]*5));struct.pack_into('<I',b,32+32*i,0o40755);parity(None,'invalid private mode '+str(i),['describe'],None,bytes(b))
  for n,b in enumerate((b'',valid[:-1],valid+b'x',b'\0'*168,b'X'*4096)):
   for cmd in ('describe',*GUARDS):parity(None,f'bad report size/format {n} {cmd}',[cmd],None,b)
  for e in exes:
   with open('/dev/full','wb') as f:
    for cmd,data in [('version',b''),('describe',valid),('guard-stage',valid)]:
     r=run(None,e,[cmd],data,stdout=f);assert r.returncode==1 and not r.stderr
   rec('local output failure',e.name)
  # Test sealed image for every dispatch command, same PID and no retained extra descriptors.
  probe=t/'probe';probe.write_bytes(layout('sealed'));probe.chmod(0o755)
  for cmd,k in DISPATCH.items():
   expected=call_direct(p,cmd)
   def observe(pid):
    matches=[]
    for fd in pathlib.Path(f'/proc/{pid}/fd').iterdir():
     if 'memfd:pz-deploy-component' in os.readlink(fd):
      with fd.open('rb') as f:
       assert fcntl.fcntl(f,getattr(fcntl,"F_GET_SEALS",1034))==0x3f and f.read()==components()[k]
      matches.append(fd)
    assert len(matches)==1
    return True
   code,b=stop_probe(p,probe,cmd,b'',observe);assert (code,b)==(expected.returncode,expected.stdout);rec('sealed exact image '+cmd,'native probe')
  # Three implementations execute each command on genuine staged trees.
  for e in exes:
   check(run(p,e,['stage'],COMP),('STAGED '+STAGE+'\n').encode())
   s=p/STAGE;old=snap(s);ino=s.stat().st_ino
   check(run(p,e,['inspect']),('OBSERVED_STAGE '+STAGE+'\n').encode())
   for i in range(3):
    r=run(p,e,['inventory']);b=r.stdout;assert records(b)[0][0]==1
    token=run(None,e,['guard-stage'],b).stdout
    check(run(p,e,['retain-'+str(i)],token),('RETAINED '+str(i)+'\n').encode());q=p/SLOTS[i];assert q.stat().st_ino==ino and snap(q)==old
    b=run(p,e,['inventory']).stdout
    check(run(None,e,['guard-retained-'+str(i)],b),token)
    check(run(p,e,['restore-'+str(i)],token),('RESTORED '+str(i)+'\n').encode());assert s.stat().st_ino==ino and snap(s)==old
   check(run(p,e,['publish']),('PUBLISHED '+DEST+'\n').encode());assert (p/DEST).stat().st_ino==ino and snap(p/DEST)==old
   check(run(p,e,['inspect']),('OBSERVED_PUBLISHED '+DEST+'\n').encode());shutil.rmtree(p/DEST);rec('all ten commands genuine stage/publish',e.name)
  # External release integrity and exact pinned extraction.
  items=tuple((R/'dist'/n).read_bytes() for n in (ARCHIVE,'release.json','SHA256SUMS'));assert items==build()==build();rec('deterministic outer release','external')
  for pos in (0,9,len(items[0])//2,len(items[0])-1):
   b=bytearray(items[0]);b[pos]^=1
   try:verify((bytes(b),*items[1:]))
   except ValueError:rec('outer archive mutation '+str(pos),'external')
   else:raise AssertionError('bad archive')
  for i in (1,2):
   b=list(items);b[i]+=b'X'
   try:verify(b)
   except ValueError:rec('outer metadata mutation '+str(i),'external')
   else:raise AssertionError('bad metadata')
  for n,b in enumerate((items[0][:-1],items[0]+b'X')):
   try:extract((b,*items[1:]),t/'bad')
   except ValueError:assert not (t/'bad').exists();rec('invalid archive no extraction '+str(n),'external')
   else:raise AssertionError('bad extraction')
  # Real minimal chroot in a user namespace: no host binaries or source tree accessible.
  jail=t/'jail';jail.mkdir(mode=0o700);kit=jail/'distribution';extract(items,kit)
  actual={str(q.relative_to(kit)) for q in kit.rglob('*') if q.is_file()};assert actual==set(files())
  for n,(b,m,_) in files().items():q=kit/n;assert q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==m
  rec('exact distribution members and modes','external')
  try:extract(items,kit)
  except FileExistsError:rec('existing outer destination refusal','external')
  else:raise AssertionError('overwrite')
  parent=jail/'install';parent.mkdir(mode=0o700);state=jail/'state';state.mkdir(mode=0o700)
  packaged='/distribution/bin/deploy-native';before=snap(kit);payload=(kit/'payload'/KP).read_bytes()
  def clean(cmd,data=b'',want=None,expect=None):
   r=run(parent if cmd in DISPATCH else None,packaged,[cmd],data,root=jail)
   if expect is not None:check(r,expect)
   else:assert r.returncode==0 and not r.stderr,(cmd,r)
   rec('chroot '+cmd if want is None else 'chroot '+want,'package-only chroot');return r.stdout
  assert clean('version',expect=VERSION)==VERSION
  clean('inspect',expect=b'EMPTY\n');b=clean('inventory');clean('describe',b,expect=describe(b))
  # Real KQ interruption in disposable parent with separate test probe, then package-only recovery.
  e=t/'kq-probe';sp.run([sys.executable,ROOT/'r23kq/layout.py',e,'file-7'],check=True,stdout=sp.DEVNULL)
  code,b=stop_probe(parent,e,'stage',payload,lambda pid:False);assert code==-signal.SIGKILL and not b;residue=snap(parent/STAGE)
  b=clean('inventory',want='interrupted stage inventory');assert records(b)[0][0]==2
  clean('describe',b,expect=describe(b),want='partial stage description')
  tok=clean('guard-stage',b,expect=guard(b,0));clean('retain-0',tok,expect=b'RETAINED 0\n');assert snap(parent/SLOTS[0])==residue
  clean('stage',payload,expect=('STAGED '+STAGE+'\n').encode());s=parent/STAGE;inode=s.stat().st_ino
  b=clean('inventory',want='exact staged after restart');assert records(b)[0][0]==1
  tok=clean('guard-stage',b,want='exact stage guard');clean('retain-1',tok,expect=b'RETAINED 1\n')
  b=clean('inventory',want='exact retained inventory');clean('guard-retained-1',b,expect=tok);clean('restore-1',tok,expect=b'RESTORED 1\n');assert s.stat().st_ino==inode
  clean('publish',expect=('PUBLISHED '+DEST+'\n').encode());clean('inspect',expect=('OBSERVED_PUBLISHED '+DEST+'\n').encode())
  assert (parent/DEST).stat().st_ino==inode and snap(parent/SLOTS[0])==residue
  # Native published verifier and downstream lifecycle using only chroot kit.
  installed=parent/DEST;inside='/install/'+DEST;frozen=snap(installed)
  check(run(installed,inside+'/bin/verify-kit',root=jail),b'VERIFIED_KIT 1.0.0\n');rec('chroot installed native verifier','package-only chroot')
  def sdk(args,data=b'',expect=None):
   r=run(state,inside+'/bin/sdk-native',args,data,root=jail,procfs=(jail/'proc').is_dir())
   if expect is not None:check(r,expect)
   else:assert r.returncode==0 and not r.stderr,(args,r)
   rec('chroot SDK '+args[0],'chroot downstream SDK');return r.stdout
  sdk(['status'],expect=b'{"current":null,"generation":0,"previous":null}\n')
  sdk(['recover-install'],expect=b'CLEAN\n')
  # Frozen downstream SDK has a dynamic signature child; minimal chroot must refuse
  # without its loader/libsodium/libc while the deployment itself is dependency-free.
  r=run(state,inside+'/bin/sdk-native',['install',0],(installed/'fixtures/r23a-lab-release.pzsdk').read_bytes(),root=jail)
  check(r,None);rec('chroot signed SDK install without system libraries refused','package-only chroot')
  # Preserve failed-state evidence; use a fresh state and provision only observed dependencies.
  state=jail/'state-with-libraries';state.mkdir(mode=0o700)
  for source in ('/lib64/ld-linux-x86-64.so.2','/lib/x86_64-linux-gnu/libc.so.6','/lib/x86_64-linux-gnu/libsodium.so.23'):
   q=jail/source.lstrip('/');q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,q)
  rec('three explicit downstream system libraries provisioned','chroot dependency fixture')
  # R23-B profile verifier additionally needs procfs magic-link resolution.
  r=run(state,inside+'/bin/sdk-native',['install',0],(installed/'fixtures/r23a-lab-release.pzsdk').read_bytes(),root=jail)
  check(r,None);rec('chroot signed SDK install with libraries but no procfs refused','chroot dependency fixture')
  state=jail/'state-with-proc';state.mkdir(mode=0o700);(jail/'proc').mkdir()
  rec('private PID/mount namespace procfs enabled','chroot dependency fixture')
  result=sdk(['install',0],(installed/'fixtures/r23a-lab-release.pzsdk').read_bytes());a=result.splitlines()[0][7:].decode();assert json.loads(result.splitlines()[1][7:])['generation']==1
  bname='.pz-stage-'+'1'*32;cname='.pz-stage-'+'2'*32;shutil.copytree(state/a,state/bname);shutil.copytree(state/a,state/cname)
  sdk(['activate',1,bname]);assert json.loads((state/'.pz-active').read_bytes())['generation']==2
  assert sdk(['inventory']).startswith(b'PZKM002\0')
  q='.pz-kl-q-'+cname[10:]+'-2';inode=(state/cname).stat().st_ino
  sdk(['quarantine',2,cname],expect=('QUARANTINED '+q+'\n').encode())
  sdk(['inspect-quarantine',2,cname],expect=('OBSERVED '+q+'\n').encode());sdk(['inspect-restore',q],expect=('RETAINED '+q+'\n').encode());sdk(['restore',2,q],expect=('RESTORED '+cname+'\n').encode());assert (state/cname).stat().st_ino==inode
  sdk(['rollback',2]);assert json.loads((state/'.pz-active').read_bytes())==dict(current=a,generation=3,previous=None)
  pending=state/'.pz-active.pending';pending.write_bytes(b'partial');pending.chmod(0o600);sdk(['recover-state']);assert not pending.exists()
  assert snap(kit)==before and snap(installed)==frozen;rec('chroot distribution and published kit unchanged','package-only chroot')
 with open(out,'w',newline='') as f:w=csv.writer(f);w.writerow(['case','status','implementations']);w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
