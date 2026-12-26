"""External test harness for authenticated native active authoring."""
import csv,fcntl,hashlib,importlib.util,json,os,pathlib,resource,shutil,signal,stat,struct,subprocess as sp,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28h'))
import test as H
from test import A,C,O,STATE,KEYRING,ANCHOR,PENDING,APENDING,KPENDING
sys.path.remove(str(ROOT/'r28h'))
spec=importlib.util.spec_from_file_location('_active_layout',R/'layout.py');L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L)
EXE=R/'dbes-author-lease';ENV={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin'}
ROWS=[]
def case(n):ROWS.append((n,'PASS'))
def call(p,a,cmd,data=b'',want=None,out=None,exe=EXE,code=None,args=(),pre=None,env=ENV):
 fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY);of=None
 try:
  assert (fd,ad)==(3,4),(fd,ad)
  if out is not None:
   of=os.open(out,os.O_RDONLY|os.O_DIRECTORY);assert of==5,of
  fds=(fd,ad) if of is None else (fd,ad,of)
  res=sp.run([exe,cmd,*args],input=data,capture_output=True,pass_fds=fds,preexec_fn=pre,env=env,timeout=30)
  if code is None:code=1 if want is None else 0
  assert res.returncode==code and res.stdout==(want if want is not None else b'') and not res.stderr,(cmd,res.returncode,res.stdout[:100],res.stderr[:100],want and want[:100])
  return res.stdout
 finally:
  if of is not None:os.close(of)
  os.close(ad);os.close(fd)
def wire(b):return b'PZ-BGF/1 linux-x86_64-elf\n'+str(len(b)).encode()+b'\nh'+b.hex().encode()+b'\n'
def new(base,name,profiles=(1,2),active=2):
 p,a=H.newpair(base,name,profiles);k,n=H.boot(p,a)
 s=H.state(p,1,active);an=H.anchor(p,a,2,k,s);H.transition(p,a,'activate',s,an)
 return p,a,k,an,s
def native_smoke(base):
 p,a=H.newpair(base,'smoke');H.deploy(p,1);H.deploy(p,2);root=p/C.DEST
 nr=root/'authoring/csv-profile-v2.pzs';b=(root/'apps/csv-profile').read_bytes()
 call(p,a,'build-v2',nr.read_bytes());case('without-keyring')
 k,n=H.boot(p,a);call(p,a,'catalog-v2');case('without-state')
 s1=H.state(p,1,1);a1=H.anchor(p,a,2,k,s1);H.transition(p,a,'activate',s1,a1);call(p,a,'build-v2',nr.read_bytes());case('baseline-refuses-authoring')
 s2=H.state(p,2,2,1);a2=H.anchor(p,a,3,k,s2);H.transition(p,a,'upgrade',s2,a2)
 call(p,a,'active-state',want=s2);case('active-state')
 call(p,a,'authority-snapshot',want=s2+k+a2);case('exact-committed-authority-snapshot')
 call(p,a,'catalog-v1',want=(root/'sdk/catalogs/r26b.pzc').read_bytes());call(p,a,'catalog-v2',want=(root/'sdk/catalogs/catalog.pzc').read_bytes());case('both-catalogs')
 call(p,a,'build-v2',nr.read_bytes(),b);case('active-CSV-exact-build')
 report=sp.run([root/'sdk/bin/pz-core','inspect'],input=b,capture_output=True,check=True).stdout
 call(p,a,'inspect',b,report);case('active-inspection')
 patch=(root/'authoring/forward.pzp').read_bytes()
 call(p,a,'patch',patch,b);case('active-patch')
 out=base/'out';out.mkdir(mode=0o700);call(p,a,'receive',wire(b),b'',out);q=out/'candidate';assert q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600;case('active-receive')
 call(p,a,'build-v1',nr.read_bytes(),code=4);case('wrong-catalog-pin')
 H.check_tree(p,1);H.check_tree(p,2);case('trees-preserved')
def matrix(base):
 p,a,k,an,s=new(base,'matrix');root=p/C.DEST
 before=H.snapshot(p,a)
 manifest=json.loads((root/'sdk/manifest.json').read_bytes())
 for ex in manifest['examples']:
  pin=ex['pin'];version={'b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c':1,'361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105':2}.get(pin)
  b=(root/'sdk'/ex['elf']).read_bytes()
  request=(root/'sdk'/ex['request']).read_bytes()
  if version:call(p,a,'build-v'+str(version),request,b);case('exact-build-'+ex['name'])
  else:
   for v in (1,2):call(p,a,'build-v'+str(v),request,code=4);case('historical-pin-refusal-'+ex['name']+'-'+str(v))
  report=sp.run([root/'sdk/bin/pz-core','inspect'],input=b,capture_output=True,check=True).stdout
  call(p,a,'inspect',b,report);case('exact-inspect-'+ex['name'])
 for q in sorted((root/'sdk/abi').iterdir()):
  cmd='abi-'+q.name.removesuffix('.json')
  if q.suffix in ('.md','.json'):call(p,a,cmd,want=q.read_bytes());case(cmd)
 assert H.snapshot(p,a)==before
 _,plain,dirs,files=C.bundle();modes=C.modes()
 for name,(off,size,mode,d) in sorted(files.items()):
  q=root/name;b=q.read_bytes();q.write_bytes(H.flip(b,0) if b else b'x')
  call(p,a,'active-state');q.write_bytes(b);case('file-mutation-'+name)
 for name in dirs:
  q=root/name;mode=modes[name];q.chmod(0o755 if mode==0o700 else 0o700)
  call(p,a,'active-state');q.chmod(mode);case('dir-mode-'+name)
 for authority,name,b in ((p,STATE,s),(p,KEYRING,k),(a,ANCHOR,an)):
  q=authority/name
  for i in range(len(b)):
   H.private_file(q,H.flip(b,i));call(p,a,'active-state');case('record-'+name+'-'+str(i))
  H.private_file(q,b)
 q=root/'apps/csv-profile';b=q.read_bytes();mode=stat.S_IMODE(q.stat().st_mode)
 q.chmod(0o644);call(p,a,'active-state');q.chmod(mode);case('wrong-exec-mode')
 q.unlink();call(p,a,'active-state');case('missing-file')
 q.symlink_to('/dev/null');call(p,a,'active-state');q.unlink();case('symlink-file')
 os.mkfifo(q,mode);call(p,a,'active-state');q.unlink();case('fifo-file')
 q.write_bytes(b);q.chmod(mode)
 link=base/'link';os.link(q,link);call(p,a,'active-state');link.unlink();case('hardlink-file')
 q=root/'sdk/extra';q.write_bytes(b'x');call(p,a,'active-state');q.unlink();case('extra-file')
 q.mkdir();call(p,a,'active-state');q.rmdir();case('extra-dir')
 (p/C.STAGE).mkdir();call(p,a,'active-state');(p/C.STAGE).rmdir();case('coexisting-stage')
 moved=p/'moved';root.rename(moved);H.exact(p,2);call(p,a,'active-state');shutil.rmtree(root);moved.rename(root);case('replaced-root-inode')
 for cmd in ('active-state','catalog-v2','build-v2'):
  call(p,a,cmd,args=('extra',));case('extra-arg-'+cmd)
 call(p,a,'arbitrary');case('unknown-command')
 out=base/'matrix-out';out.mkdir(mode=0o700)
 call(p,a,'check-output',want=b'OUTPUT_OK\n',out=out);case('output-check')
 for dst in (p,a,root,root/'sdk'):
  call(p,a,'check-output',out=dst);call(p,a,'receive',wire(b),out=dst);case('managed-output-refusal-'+str(dst.relative_to(base)))
 out.chmod(0o755);call(p,a,'check-output',out=out);case('public-output-refusal');out.chmod(0o700)
 call(p,a,'check-output');call(p,a,'receive',wire(b));case('missing-output-fd')
 call(p,a,'receive',wire(b),b'',out);saved=out/'candidate'
 fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY);of=os.open(out,os.O_DIRECTORY)
 try:
  r=sp.run([EXE,'receive'],input=wire(b),capture_output=True,pass_fds=(fd,ad,of),timeout=30,env=ENV)
  assert r.returncode!=0 and saved.read_bytes()==b and stat.S_IMODE(saved.stat().st_mode)==0o600
 finally:
  os.close(of);os.close(ad);os.close(fd)
 case('duplicate-receive-no-overwrite')
 for cmd in ('active-state','catalog-v2'):
  call(p,a,cmd,exe=EXE,want=s if cmd=='active-state' else (root/'sdk/catalogs/catalog.pzc').read_bytes());case('restored-'+cmd)
 H.check_tree(p,1);H.check_tree(p,2);case('matrix-trees-preserved')
 s2=H.state(p,2,0);a2=H.anchor(p,a,3,k,s2);H.transition(p,a,'rollback',s2,a2)
 call(p,a,'catalog-v2');case('deactivated-refusal')
 H.private_file(p/STATE,s);call(p,a,'catalog-v2');H.private_file(p/STATE,s2);case('state-only-rollback-refusal')
 H.private_file(a/ANCHOR,an);call(p,a,'catalog-v2');H.private_file(a/ANCHOR,a2);case('anchor-only-rollback-refusal')
 H.statuses(p,a,k,a2,s2)
def races(base):
 for marker in ('after-tree','after-seal'):
  p,a,k,an,s=new(base,marker);root=p/C.DEST;exe=base/(marker+'.elf');exe.write_bytes(L.layout(marker));exe.chmod(0o700)
  gate=root/'sdk/bin/pz-sdk';original=gate.read_bytes()
  request=(root/'authoring/csv-profile-v2.pzs').read_bytes();expected=(root/'apps/csv-profile').read_bytes()
  fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY)
  try:
   with tempfile.TemporaryFile() as f:
    f.write(request);f.seek(0)
    child=sp.Popen([exe,'build-v2'],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(fd,ad),env=ENV)
    try:
     for _ in range(5000):
      n,status=os.waitpid(child.pid,os.WUNTRACED|os.WNOHANG)
      if n:assert os.WIFSTOPPED(status);break
      time.sleep(.003)
     else:raise AssertionError('probe timeout')
     for path in (p,a,root):
      lk=os.open(path,os.O_DIRECTORY)
      try:
       try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
       except BlockingIOError:pass
       else:raise AssertionError(('lock not held',path))
      finally:os.close(lk)
     z=sp.run([H.TRANS,'status'],pass_fds=(fd,ad),capture_output=True,env=ENV,timeout=5)
     assert (z.returncode,z.stdout,z.stderr)==(1,b'',b'');case(marker+'-locks')
     gate.write_bytes(H.flip(original,0));os.kill(child.pid,signal.SIGCONT)
     stdout,stderr=child.communicate(timeout=30)
     assert (child.returncode,stdout,stderr)==((1,b'',b'') if marker=='after-tree' else (0,expected,b'')),(marker,child.returncode,stderr)
     case(marker+'-tool-mutation')
    finally:
     if child.poll() is None:child.kill();child.wait()
     gate.write_bytes(original)
  finally:os.close(ad);os.close(fd)
  H.check_tree(p,2);call(p,a,'active-state',want=s);case(marker+'-recovery')
def isolated(base):
 p,a,k,an,s=new(base,'isolated');jail=base/'jail';jail.mkdir();shutil.copyfile(EXE,jail/EXE.name);(jail/EXE.name).chmod(0o755)
 for path in ('/lib64/ld-linux-x86-64.so.2','/lib/x86_64-linux-gnu/libsodium.so.23','/lib/x86_64-linux-gnu/libc.so.6'):
  dst=jail/path.lstrip('/');dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dst);dst.chmod(0o755)
 assert not (jail/'proc').exists() and not (jail/'etc').exists()
 root=p/C.DEST;out=base/'isolated-out';out.mkdir(mode=0o700);b=(root/'apps/csv-profile').read_bytes()
 report=sp.run([root/'sdk/bin/pz-core','inspect'],input=b,capture_output=True,check=True).stdout
 for cmd,data,want,output in [('active-state',b'',s,None),('catalog-v2',b'',(root/'sdk/catalogs/catalog.pzc').read_bytes(),None),('build-v2',(root/'authoring/csv-profile-v2.pzs').read_bytes(),b,None),('inspect',b,report,None),('receive',wire(b),b'',out)]:
  fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY);of=os.open(output,os.O_DIRECTORY) if output else None
  try:
   assert (fd,ad)==(3,4)
   z=sp.run(['unshare','-Urnpf','--kill-child','chroot',str(jail),'/'+EXE.name,cmd],input=data,capture_output=True,pass_fds=(fd,ad) if of is None else (fd,ad,of),env=ENV,timeout=40)
   assert (z.returncode,z.stdout,z.stderr)==(0,want,b''),(cmd,z.returncode,z.stderr,z.stdout[:100])
  finally:
   if of is not None:os.close(of)
   os.close(ad);os.close(fd)
  case('isolated-'+cmd)
 assert (out/'candidate').read_bytes()==b
 H.check_tree(p,2);case('isolated-tree-preserved')
def pending(base):
 p,a=H.newpair(base,'pending',(1,2));k,_=H.boot(p,a)
 s1=H.state(p,1,1);a1=H.anchor(p,a,2,k,s1);H.transition(p,a,'activate',s1,a1)
 s2=H.state(p,2,2,1);a2=H.anchor(p,a,3,k,s2)
 exe=base/'pending-probe';exe.write_bytes(H.layout('after-rename'));exe.chmod(0o700)
 H.probe(p,a,exe,'upgrade',s2+a2)
 before=H.snapshot(p,a);call(p,a,'active-state',want=s2);call(p,a,'authority-snapshot',want=s2+k+a2);assert H.snapshot(p,a)==before
 case('interrupted-committed-state-pending-anchor-readonly');case('effective-pending-anchor-snapshot')
 H.statuses(p,a,k,a2,s2)
 s3=H.state(p,3,1);a3=H.anchor(p,a,4,k,s3);H.transition(p,a,'rollback',s3,a3)
 call(p,a,'active-state');case('pending-recovery-then-rollback-refusal')
def authority(base):
 p,a,k,an,s=new(base,'authority');q=base/'other';q.mkdir(mode=0o700)
 call(p,p,'active-state');case('same-authority-refusal')
 call(p,q,'active-state');case('foreign-anchor-refusal')
 call(q,a,'active-state');case('foreign-parent-refusal')
 for d in (p,a):
  d.chmod(0o755);call(p,a,'active-state');d.chmod(0o700);case('authority-mode-'+d.name)
 # Sign an otherwise structurally valid state with revoked key A and bind it
 # to a valid root-signed anchor/keyring. Native release authorization must fail.
 k2=H.keys(p,a,2,((1,2,'A'),(2,1,'B')))
 a2=H.anchor(p,a,3,k2,s)
 H.private_file(p/KEYRING,k2);H.private_file(a/ANCHOR,a2)
 before=H.snapshot(p,a);call(p,a,'active-state');assert H.snapshot(p,a)==before;case('revoked-release-signer')
 H.private_file(p/KEYRING,k);H.private_file(a/ANCHOR,an)
 # A valid signature alone is insufficient when parent inode is wrong.
 bad=H.state(p,1,2,parent_ino=p.stat().st_ino+1)
 H.private_file(p/STATE,bad);H.private_file(a/ANCHOR,H.anchor(p,a,2,k,bad));call(p,a,'active-state');case('signed-wrong-parent')
 H.private_file(p/STATE,s);H.private_file(a/ANCHOR,an)
 call(p,a,'active-state',want=s);case('authority-restored')
 call(p,a,'authority-snapshot',want=s+k+an);case('authority-snapshot-restored')
 call(p,a,'build-v2',(p/C.DEST/'authoring/csv-profile-v2.pzs').read_bytes(),pre=lambda:resource.setrlimit(resource.RLIMIT_NOFILE,(128,128)));case('low-fd-limit-fails-closed')
def lifetime(base):
 # Prefill a pipe with the first byte of the exact request. Native
 # admission never reads stdin; FIONREAD=0 proves the selected frozen
 # tool has started consuming it. Withhold the remainder to block it.
 # This works without ptrace or procfs introspection.
 p,a,k,an,s=new(base,'lifetime');root=p/C.DEST
 b=(root/'apps/csv-profile').read_bytes()
 r=(root/'authoring/csv-profile-v2.pzs').read_bytes()
 v1=(root/'sdk/requests/native-relay.pzs').read_bytes();b1=(root/'sdk/examples/native-relay').read_bytes()
 patch=(root/'authoring/forward.pzp').read_bytes()
 report=sp.run([root/'sdk/bin/pz-core','inspect'],input=b,capture_output=True,check=True).stdout
 out=base/'lifetime-out';out.mkdir(mode=0o700)
 s2=H.state(p,2,0);a2=H.anchor(p,a,3,k,s2)
 fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY);of=os.open(out,os.O_DIRECTORY)
 assert (fd,ad,of)==(3,4,5)
 children=[];writers={}
 def spawn(cmd,data,output=False,tag=None):
  rd,wr=os.pipe();os.write(wr,data[:1])
  try:
   ch=sp.Popen([EXE,cmd],stdin=rd,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(fd,ad,of) if output else (fd,ad),env=ENV)
   children.append(ch);writers[ch]=wr
   for _ in range(5000):
    remaining=struct.unpack('i',fcntl.ioctl(rd,0x541b,struct.pack('i',0)))[0]
    assert ch.poll() is None,(cmd,ch.returncode)
    if remaining==0:break
    time.sleep(.003)
   else:raise AssertionError(('native-tool input consumption timeout',cmd))
   case('actual-tool-input-consumed-'+(tag or cmd))
   return ch
  finally:os.close(rd)
 def busy(tag):
  for path in (p,a,root):
   lk=os.open(path,os.O_DIRECTORY)
   try:
    try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:pass
    else:raise AssertionError(('exclusive lock should fail',tag,path))
   finally:os.close(lk)
  z=sp.run([H.TRANS,'rollback'],input=s2+a2,capture_output=True,pass_fds=(fd,ad),env=ENV,timeout=10)
  assert (z.returncode,z.stdout,z.stderr)==(1,b'',b''),(tag,z.returncode)
  case('rollback-refused-during-'+tag)
 def finish(ch,data,want,tag):
  wr=writers.pop(ch)
  try:
   payload=memoryview(data)[1:]
   while payload:payload=payload[os.write(wr,payload):]
  finally:os.close(wr)
  o,e=ch.communicate(timeout=30);assert (ch.returncode,o,e)==(0,want,b''),(tag,ch.returncode,o[:40],e)
  case('actual-operation-exact-'+tag)
 try:
  before=H.snapshot(p,a)
  # A data-selector output larger than a small pipe blocks the native
  # manager's write loop: its locks must remain until all output drains.
  data_child=sp.Popen([EXE,'catalog-v2'],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(fd,ad),env=ENV,pipesize=4096)
  children.append(data_child)
  for _ in range(5000):
   unread=struct.unpack('i',fcntl.ioctl(data_child.stdout.fileno(),0x541b,struct.pack('i',0)))[0]
   assert data_child.poll() is None
   if unread>=4096:break
   time.sleep(.003)
  else:raise AssertionError('catalog output did not fill pipe')
  busy('blocked-catalog-output')
  o,e=data_child.communicate(timeout=30);assert (data_child.returncode,o,e)==(0,(root/'sdk/catalogs/catalog.pzc').read_bytes(),b'');case('blocked-catalog-exact-output')
  one=spawn('build-v2',r);two=spawn('inspect',b)
  busy('parallel-build-and-inspect')
  k2=H.keys(p,a,2,((1,1,'A'),(2,1,'B')));an2=H.anchor(p,a,3,k2,s)
  z=sp.run([H.TRANS,'keyring-update'],input=k2+an2,capture_output=True,pass_fds=(fd,ad),env=ENV,timeout=10)
  assert (z.returncode,z.stdout,z.stderr)==(1,b'',b'');case('keyring-update-refused-during-native-tools')
  finish(one,r,b,'build-v2');busy('inspect-alone')
  finish(two,b,report,'inspect')
  one=spawn('build-v1',v1);two=spawn('patch',patch)
  busy('parallel-v1-and-patch')
  finish(one,v1,b1,'build-v1');busy('patch-alone')
  finish(two,patch,b,'patch')
  one=spawn('receive',wire(b),True);busy('receive')
  finish(one,wire(b),b'','receive');assert (out/'candidate').read_bytes()==b;case('lifetime-receive-bytes')
  # Abandon an actual blocked native tool: only that process owns the
  # lease, and kernel teardown must release all descriptions.
  one=spawn('build-v2',r,tag='abandoned-build');os.kill(one.pid,signal.SIGSTOP);busy('stopped-native-tool')
  one.kill();assert one.wait(timeout=10)==-signal.SIGKILL
  os.close(writers.pop(one));one.stdout.close();one.stderr.close();case('actual-tool-sigkill')
  assert H.snapshot(p,a)==before;case('failed-transitions-no-authority-change')
  for path in (p,a,root):
   lk=os.open(path,os.O_DIRECTORY)
   try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
   finally:os.close(lk)
  case('all-locks-released-after-exit')
  z=sp.run([H.TRANS,'rollback'],input=s2+a2,capture_output=True,pass_fds=(fd,ad),env=ENV,timeout=10)
  assert (z.returncode,z.stdout,z.stderr)==(0,s2,b'');case('deactivate-after-last-tool-exit')
 finally:
  for wr in writers.values():os.close(wr)
  for ch in children:
   if ch.poll() is None:ch.kill();ch.wait()
   for f in (ch.stdin,ch.stdout,ch.stderr):
    if f is not None and not f.closed:f.close()
  os.close(of);os.close(ad);os.close(fd)
 call(p,a,'build-v2',r);case('no-new-build-after-deactivation');call(p,a,'authority-snapshot');case('no-snapshot-after-deactivation')
 H.check_tree(p,1);H.check_tree(p,2);case('lifetime-trees-exact')
def main(path):
 with tempfile.TemporaryDirectory(dir=ROOT,prefix='.r28j-test-') as td:
  base=pathlib.Path(td);native_smoke(base);matrix(base);races(base);isolated(base);pending(base);authority(base);lifetime(base)
 assert len(set(n for n,_ in ROWS))==len(ROWS)
 with path.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','status']);w.writerows(ROWS)
 print(len(ROWS),'native case groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
