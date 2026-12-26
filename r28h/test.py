"""External authenticated lifecycle, oracle and failure tests; no runtime Python."""
import csv,ctypes as CT,fcntl,hashlib,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile,time
import oracle as O
from layout import layout,STATE_MARKS,SA_MARKS,KR_MARKS,AN_MARKS,FAILS,STATE,PENDING,KEYRING,KPENDING,ANCHOR,APENDING
from profiles import A,C,ROOT,R
TRANS=R/'dbes-transition-11';OLD=ROOT/'r29d/dbes-transition-keyring'
PROFILES={1:A,2:C};ENV={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin'}
VERSION=b'Project Zero DBES Core 1.0.0-lab linux-x86_64\n';EMPTY=b'EMPTY\n'
ROWS=[]
def case(s):ROWS.append((s,'PASS'))
def flip(b,i):return b[:i]+bytes([b[i]^1])+b[i+1:]
def private_file(p,b):p.write_bytes(b);p.chmod(0o600)
def snapshot(p,a):
 out={}
 for root in (p,a):
  for q in sorted(root.iterdir()):
   if q.name in (A.DEST,C.DEST,A.STAGE,C.STAGE):continue
   s=q.lstat();out[(str(root),q.name)]=(s.st_mode,s.st_ino,s.st_size,s.st_mtime_ns,q.read_bytes() if stat.S_ISREG(s.st_mode) else os.readlink(q) if stat.S_ISLNK(s.st_mode) else None)
 return out
def invoke(p,a,cmd,data=b'',want=None,exe=TRANS,pre=None,extra=(),args=()):
 fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY)
 try:
  assert (fd,ad)==(3,4),(fd,ad)
  res=sp.run([str(exe),cmd,*args],input=data,capture_output=True,pass_fds=(fd,ad,*extra),preexec_fn=pre,env=ENV,timeout=35)
  assert (res.returncode,res.stdout,res.stderr)==(1,b'',b'') if want is None else (res.returncode,res.stdout,res.stderr)==(0,want,b''),(cmd,res.returncode,res.stdout[:100],res.stderr[:100],want and want[:100])
  return res.stdout
 finally:os.close(ad);os.close(fd)
def deploy(p,v):
 prof=PROFILES[v];exe=ROOT/('r28e/dbes-deploy-rc2' if v==1 else 'r28g/dbes-deploy')
 fd=os.open(p,os.O_DIRECTORY)
 try:
  assert fd==3
  for cmd,data,prefix in [('stage',prof.bundle()[0],b'STAGED '),('publish',b'',b'PUBLISHED '),('inspect',b'',b'OBSERVED_PUBLISHED ')]:
   res=sp.run([exe,cmd],input=data,capture_output=True,pass_fds=(fd,),env=ENV,timeout=35)
   assert res.returncode==0 and res.stdout.startswith(prefix) and not res.stderr,(cmd,res)
 finally:os.close(fd)
def exact(p,v):
 comp,plain,dirs,files=PROFILES[v].bundle();dm=PROFILES[v].modes();root=p/PROFILES[v].DEST
 root.mkdir(mode=0o700)
 for d in dirs[1:]:
  (root/d).mkdir(mode=dm[d]);(root/d).chmod(dm[d])
 for n,(off,size,mode,d) in files.items():
  q=root/n;q.write_bytes(plain[off:off+size]);q.chmod(mode)
def check_tree(p,v):
 comp,plain,dirs,files=PROFILES[v].bundle();dm=PROFILES[v].modes();root=p/PROFILES[v].DEST
 assert {str(q.relative_to(root)) for q in root.rglob('*')}==set(dirs[1:])|set(files)
 for d in dirs:
  s=(root/d).lstat();assert stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==dm[d] and s.st_uid==os.geteuid()
 for n,(off,size,mode,d) in files.items():
  q=root/n;s=q.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==mode and q.read_bytes()==plain[off:off+size]
def slot(p,v):
 if v==0:return bytes(56)
 st=(p/PROFILES[v].DEST).stat();return struct.pack('<QQQ',v,st.st_dev,st.st_ino)+bytes.fromhex(PROFILES[v].CHASH)
def state(p,gen,cur,prev=0,k=1,key='A',**kw):
 return O.state_record(p,gen,k,O.release_signer(key),slot(p,cur),slot(p,prev),**kw)
def keys(p,a,gen=1,entries=((1,1,'A'),),**kw):
 return O.keyring_record(p,a,gen,[(i,s,O.release_public(k)) for i,s,k in entries],**kw)
def anchor(p,a,seq,kr,st=None,**kw):return O.anchor_record(p,a,seq,kr,state=st,**kw)
def boot(p,a,kr=None,an=None):
 kr=kr or keys(p,a);an=an or anchor(p,a,1,kr)
 invoke(p,a,'keyring-bootstrap',kr+an,kr);return kr,an
def update(p,a,kr,an):invoke(p,a,'keyring-update',kr+an,kr)
def transition(p,a,cmd,st,an):invoke(p,a,cmd,st+an,st)
def statuses(p,a,kr,an,st=None):
 invoke(p,a,'keyring-status',want=kr);invoke(p,a,'anchor-status',want=an);invoke(p,a,'status',want=st if st is not None else EMPTY)
def newpair(base,name,profiles=()):
 p=base/name;a=base/(name+'-anchor');p.mkdir(mode=0o700);a.mkdir(mode=0o700)
 for v in profiles:exact(p,v)
 return p,a
def core(p,a,v):
 root=p/PROFILES[v].DEST;legacy=root if v==1 else root/'legacy-rc2';exe=root/('r25g/pz-core' if v==1 else 'sdk/bin/pz-core')
 sample=(legacy/'r27a/fixtures/v2.elf').read_bytes()
 expected=sp.run([exe,'inspect'],input=sample,capture_output=True,env=ENV,check=True).stdout
 for cmd,data,want in [('core-version',b'',VERSION),('core-catalog',b'',(legacy/'r25g/manifest.json').read_bytes()),('core-build',(legacy/'r25g/fixtures/forward.pzir').read_bytes(),(legacy/'r25g/fixtures/streamdigest-v2.elf').read_bytes()),('core-inspect',sample,expected)]:
  invoke(p,a,cmd,data,want);case(f'active-profile-{v}-{cmd}')
class Filter(CT.Structure):_fields_=[('code',CT.c_ushort),('jt',CT.c_ubyte),('jf',CT.c_ubyte),('k',CT.c_uint32)]
class Prog(CT.Structure):_fields_=[('len',CT.c_ushort),('filter',CT.POINTER(Filter))]
def deny(*nums):
 ins=[(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,0x00050001),
      (0x20,0,0,12),(0x15,1,0,0),(0x06,0,0,0x7fff0000),
      (0x20,0,0,8),(0x35,1,0,0x401000),(0x06,0,0,0x7fff0000),
      (0x35,0,1,0x420000),(0x06,0,0,0x7fff0000),(0x20,0,0,0)]
 for n in nums:ins.extend(((0x15,0,1,n),(0x06,0,0,0x00050001)))
 ins.append((0x06,0,0,0x7fff0000));arr=(Filter*len(ins))(*(Filter(*i) for i in ins));pr=Prog(len(ins),arr)
 lib=CT.CDLL(None,use_errno=True)
 if lib.prctl(38,1,0,0,0) or lib.prctl(22,2,CT.byref(pr),0,0):os._exit(77)
def probe(p,a,exe,cmd,data):
 fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY)
 try:
  assert (fd,ad)==(3,4)
  with tempfile.TemporaryFile() as f:
   f.write(data);f.seek(0)
   ch=sp.Popen([exe,cmd],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(fd,ad),env=ENV)
   try:
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
     n,s=os.waitpid(ch.pid,os.WUNTRACED|os.WNOHANG)
     if n:assert os.WIFSTOPPED(s),(exe,cmd,s);break
     time.sleep(.003)
    else:raise AssertionError(('probe timeout',exe))
    # Do not call invoke while FDs3/4 held in harness; explicit inherited authority.
    for checkcmd in ('status','anchor-status'):
     z=sp.run([TRANS,checkcmd],pass_fds=(fd,ad),capture_output=True,env=ENV,timeout=5)
     assert (z.returncode,z.stdout,z.stderr)==(1,b'',b'')
    # Verify both directories independently locked by the stopped native process.
    for path in (p,a):
     lock=os.open(path,os.O_DIRECTORY)
     try:
      try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
      except BlockingIOError:pass
      else:raise AssertionError('lock not held')
     finally:os.close(lock)
    ch.kill();assert ch.wait(timeout=5)==-signal.SIGKILL
   finally:
    if ch.poll() is None:ch.kill();ch.wait()
    ch.stdout.close();ch.stderr.close()
 finally:os.close(ad);os.close(fd)
def smoke(base):
 p,a=newpair(base,'smoke')
 deploy(p,1);deploy(p,2);check_tree(p,1);check_tree(p,2);case('real-native-publication-both-profiles')
 statuses(p,a,EMPTY,EMPTY);kr,an=boot(p,a);statuses(p,a,kr,an);case('bootstrap')
 s1=state(p,1,1);a1=anchor(p,a,2,kr,s1);transition(p,a,'activate',s1,a1);statuses(p,a,kr,a1,s1);core(p,a,1);case('baseline-activation')
 s2=state(p,2,2,1);a2=anchor(p,a,3,kr,s2);transition(p,a,'upgrade',s2,a2);statuses(p,a,kr,a2,s2);core(p,a,2);case('new-candidate-upgrade')
 s3=state(p,3,1);a3=anchor(p,a,4,kr,s3);transition(p,a,'rollback',s3,a3);statuses(p,a,kr,a3,s3);case('rollback-to-baseline')
 k2=keys(p,a,2,((1,1,'A'),(2,1,'B')));a4=anchor(p,a,5,k2,s3);update(p,a,k2,a4);statuses(p,a,k2,a4,s3);case('rotation')
 s4=state(p,4,2,1,2,'B');a5=anchor(p,a,6,k2,s4);transition(p,a,'upgrade',s4,a5)
 k3=keys(p,a,3,((1,2,'A'),(2,1,'B')));a6=anchor(p,a,7,k3,s4);update(p,a,k3,a6);statuses(p,a,k3,a6,s4);case('sticky-revocation')
 s5=state(p,5,1,0,2,'B');a7=anchor(p,a,8,k3,s5);transition(p,a,'rollback',s5,a7);statuses(p,a,k3,a7,s5)
 s6=state(p,6,0,0,2,'B');a8=anchor(p,a,9,k3,s6);transition(p,a,'rollback',s6,a8);statuses(p,a,k3,a8,s6);invoke(p,a,'core-version');case('deactivate')
 s7=state(p,7,2,0,2,'B');a9=anchor(p,a,10,k3,s7);transition(p,a,'activate',s7,a9);statuses(p,a,k3,a9,s7);core(p,a,2);case('direct-candidate-activation')
 moved=p/'moved';(p/C.DEST).rename(moved);invoke(p,a,'status');invoke(p,a,'core-version')
 s8=state(p,8,0,0,2,'B');a10=anchor(p,a,11,k3,s8);transition(p,a,'rollback',s8,a10);statuses(p,a,k3,a10,s8);moved.rename(p/C.DEST);case('deactivate-with-missing-current')
 check_tree(p,1);check_tree(p,2);case('both-trees-preserved')

def mutations(base):
 p,a=newpair(base,'mutations',(1,2));kr=keys(p,a);an=anchor(p,a,1,kr);b=kr+an;before=snapshot(p,a)
 for i in range(len(b)):
  invoke(p,a,'keyring-bootstrap',flip(b,i));assert snapshot(p,a)==before;case('bootstrap-byte-'+str(i))
 for v in (b'',kr,b[:-1],b+b'x'):
  invoke(p,a,'keyring-bootstrap',v);assert snapshot(p,a)==before;case('bootstrap-framing-'+str(len(v)))
 # Validly root-signed semantic negatives: keyring and anchor bindings.
 for tag,bad in [('zero-gen',keys(p,a,0)),('wrong-parent',keys(p,a,parent_ino=p.stat().st_ino+1)),('wrong-anchor',keys(p,a,anchor_ino=a.stat().st_ino+1)),('unknown-status',keys(p,a,entries=((1,3,'A'),))),('duplicate-id',keys(p,a,entries=((1,1,'A'),(1,1,'B')))),('duplicate-pub',keys(p,a,entries=((1,1,'A'),(2,1,'A')))),('empty',keys(p,a,entries=())),('zero-id',keys(p,a,entries=((0,1,'A'),)))]:
  invoke(p,a,'keyring-bootstrap',bad+anchor(p,a,1,bad));assert snapshot(p,a)==before;case('bootstrap-semantic-'+tag)
 for tag,bad in [('zero-seq',anchor(p,a,0,kr)),('bad-parent',anchor(p,a,1,kr,parent_ino=p.stat().st_ino+1)),('bad-anchor',anchor(p,a,1,kr,anchor_ino=a.stat().st_ino+1)),('wrong-keyring-gen',anchor(p,a,1,kr,keyring_generation=2)),('state-present',anchor(p,a,1,kr,state_generation=1,state_hash=b'x'*32)),('bad-zero-state',anchor(p,a,1,kr,state_hash=b'x'*32))]:
  invoke(p,a,'keyring-bootstrap',kr+bad);assert snapshot(p,a)==before;case('anchor-semantic-'+tag)
 boot(p,a,kr,an);st=state(p,1,2);a2=anchor(p,a,2,kr,st);req=st+a2;before=snapshot(p,a)
 for i in range(len(req)):
  invoke(p,a,'activate',flip(req,i));assert snapshot(p,a)==before;case('activation-composite-byte-'+str(i))
 for v in (b'',st,req[:-1],req+b'x'):
  invoke(p,a,'activate',v);assert snapshot(p,a)==before;case('activation-framing-'+str(len(v)))
 # Re-sign incorrect meanings; signatures alone must not grant authority.
 for tag,bad in [('generation-skip',state(p,2,2)),('inactive',state(p,1,0)),('previous-on-activate',state(p,1,2,1)),('wrong-parent',state(p,1,2,parent_ino=p.stat().st_ino+1)),('unknown-key',state(p,1,2,k=2,key='B')),('wrong-release-key',state(p,1,2,key='B'))]:
  invoke(p,a,'activate',bad+anchor(p,a,2,kr,bad));assert snapshot(p,a)==before;case('activation-semantic-'+tag)
 for tag,off in [('wrong-tree-inode',56),('wrong-tree-digest',64),('wrong-profile-id',24)]:
  bad=O.sign(flip(st[:152],off),O.release_signer('A'));invoke(p,a,'activate',bad+anchor(p,a,2,kr,bad));assert snapshot(p,a)==before;case('activation-semantic-'+tag)
 for tag,bad in [('old-seq',anchor(p,a,1,kr,st)),('wrong-state-gen',anchor(p,a,2,kr,st,state_generation=2)),('wrong-state-hash',anchor(p,a,2,kr,st,state_hash=b'x'*32)),('wrong-keyring',anchor(p,a,2,keys(p,a,2),st))]:
  invoke(p,a,'activate',st+bad);assert snapshot(p,a)==before;case('state-anchor-semantic-'+tag)
 transition(p,a,'activate',st,a2);statuses(p,a,kr,a2,st)
 # Every committed byte in all three records fails closed.
 for root,name,original in ((p,KEYRING,kr),(a,ANCHOR,a2),(p,STATE,st)):
  q=root/name
  for i in range(len(original)):
   private_file(q,flip(original,i));invoke(p,a,'status');invoke(p,a,'core-version');case('committed-'+name+'-byte-'+str(i))
  private_file(q,original)
 statuses(p,a,kr,a2,st);case('restore-exact-after-committed-mutations')
 # Keyring updates cannot replace existing public keys, remove IDs or undo revocation.
 k2=keys(p,a,2,((1,1,'A'),(2,1,'B')));a3=anchor(p,a,3,k2,st);req=k2+a3;before=snapshot(p,a)
 for i in range(len(req)):
  invoke(p,a,'keyring-update',flip(req,i));assert snapshot(p,a)==before;case('keyring-update-composite-byte-'+str(i))
 for tag,bad in [('nonmonotonic',keys(p,a,1)),('removed-id',keys(p,a,2,((2,1,'B'),))),('replaced-key',keys(p,a,2,((1,1,'B'),))),('new-revoked',keys(p,a,2,((1,1,'A'),(2,2,'B'))))]:
  invoke(p,a,'keyring-update',bad+anchor(p,a,3,bad,st));assert snapshot(p,a)==before;case('keyring-update-semantic-'+tag)
 update(p,a,k2,a3)
 s2=state(p,2,0,0,2,'B');a4=anchor(p,a,4,k2,s2);transition(p,a,'rollback',s2,a4)
 k3=keys(p,a,3,((1,2,'A'),(2,1,'B')));a5=anchor(p,a,5,k3,s2);update(p,a,k3,a5)
 for tag,bad in [('revive-revoked',keys(p,a,4,((1,1,'A'),(2,1,'B')))),('remove-revoked',keys(p,a,4,((2,1,'B'),)))]:
  before=snapshot(p,a);invoke(p,a,'keyring-update',bad+anchor(p,a,6,bad,s2));assert snapshot(p,a)==before;case(tag)
 s3=state(p,3,2);invoke(p,a,'activate',s3+anchor(p,a,6,k3,s3));case('revoked-release-signature-refused')
 k4=keys(p,a,4,((1,2,'A'),(2,2,'B')));a6=anchor(p,a,6,k4,s2);update(p,a,k4,a6)
 invoke(p,a,'keyring-status',want=k4);invoke(p,a,'anchor-status',want=a6);invoke(p,a,'status');invoke(p,a,'core-version');case('all-revoked-fail-closed-with-anchor')
def tree_faults(base):
 p,a=newpair(base,'tree-faults',(1,2));kr,an=boot(p,a)
 s1=state(p,1,1);a1=anchor(p,a,2,kr,s1);transition(p,a,'activate',s1,a1)
 s2=state(p,2,2,1);a2=anchor(p,a,3,kr,s2);req=s2+a2;before=snapshot(p,a)
 root=p/C.DEST;_,_,dirs,files=C.bundle();dm=C.modes()
 for n in files:
  q=root/n;b=q.read_bytes();q.write_bytes(flip(b,0) if b else b'x')
  invoke(p,a,'upgrade',req);assert snapshot(p,a)==before;q.write_bytes(b);case('target-file-mutation-'+n)
 for n in dirs:
  q=root/n;m=dm[n];q.chmod(0o700 if m==0o755 else 0o755)
  invoke(p,a,'upgrade',req);assert snapshot(p,a)==before;q.chmod(m);case('target-directory-mode-'+(n or '.'))
 q=root/'apps/csv-profile';b=q.read_bytes();mode=stat.S_IMODE(q.stat().st_mode)
 for typ in ('missing','symlink','hardlink','fifo','dir','mode','extra-file','extra-dir'):
  outside=base/'outside';outside.write_bytes(b);outside.chmod(mode)
  if typ in ('missing','symlink','hardlink','fifo','dir'):
   q.unlink()
   if typ=='symlink':q.symlink_to(outside)
   if typ=='hardlink':os.link(outside,q)
   if typ=='fifo':os.mkfifo(q,mode)
   if typ=='dir':q.mkdir()
  elif typ=='mode':q.chmod(0o600)
  elif typ=='extra-file':(root/'extra').write_bytes(b'x')
  else:(root/'extra').mkdir()
  invoke(p,a,'upgrade',req);assert snapshot(p,a)==before and outside.read_bytes()==b
  if typ in ('missing','symlink','hardlink','fifo','dir'):
   if typ=='dir':q.rmdir()
   elif typ!='missing':q.unlink()
   q.write_bytes(b);q.chmod(mode)
  elif typ=='mode':q.chmod(mode)
  elif typ=='extra-file':(root/'extra').unlink()
  else:(root/'extra').rmdir()
  outside.unlink();case('target-member-'+typ)
 for v in (1,2):
  stage=p/PROFILES[v].STAGE;stage.mkdir();invoke(p,a,'upgrade',req);assert snapshot(p,a)==before;stage.rmdir();case('ambiguous-stage-final-'+str(v))
 for v in (1,2):
  f=os.open(p/PROFILES[v].DEST,os.O_DIRECTORY);lock=fcntl.fcntl(f,fcntl.F_DUPFD_CLOEXEC,10);os.close(f);fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:invoke(p,a,'upgrade',req);assert snapshot(p,a)==before
  finally:os.close(lock)
  case('root-lock-denial-'+str(v))
 for no in (17,74,73,316,436):
  invoke(p,a,'upgrade',req,pre=lambda:deny(no));assert (p/STATE).read_bytes()==s1
  # rename denial can leave authenticated pending files; current anchor remains valid.
  statuses(p,a,kr,a1,s1);case('upgrade-real-syscall-denial-'+str(no))
 transition(p,a,'upgrade',s2,a2);statuses(p,a,kr,a2,s2)
 # Active state refuses corruption; rollback may still restore an exact previous release.
 q.write_bytes(flip(b,0));invoke(p,a,'status');invoke(p,a,'core-version')
 s3=state(p,3,1);a3=anchor(p,a,4,kr,s3);transition(p,a,'rollback',s3,a3);statuses(p,a,kr,a3,s3);assert q.read_bytes()==flip(b,0);q.write_bytes(b);case('rollback-with-corrupt-current-preserves-bytes')
 # Replace exact tree with different inode; digest is insufficient to authorize it.
 old=p/'moved-new';root.rename(old);exact(p,2);s4=state(p,4,2,1);bad=O.sign(s4[:56]+s2[56:64]+s4[64:152],O.release_signer('A'))
 invoke(p,a,'upgrade',bad+anchor(p,a,5,kr,bad));shutil.rmtree(root);old.rename(root);case('exact-tree-replacement-identity-rejected')
 check_tree(p,1);check_tree(p,2)
def freshness(base):
 p,a=newpair(base,'freshness',(1,2));kr,an=boot(p,a)
 s1=state(p,1,1);a1=anchor(p,a,2,kr,s1);transition(p,a,'activate',s1,a1)
 s2=state(p,2,2,1);a2=anchor(p,a,3,kr,s2);transition(p,a,'upgrade',s2,a2)
 for tag,q,old,new in [('state-only',p/STATE,s1,s2),('anchor-only',a/ANCHOR,a1,a2)]:
  private_file(q,old);invoke(p,a,'status');invoke(p,a,'core-version');private_file(q,new);statuses(p,a,kr,a2,s2);case('rollback-detected-'+tag)
 # An older pending anchor cannot make rolled-back state effective.
 private_file(p/STATE,s1);private_file(a/APENDING,a1);invoke(p,a,'status');private_file(p/STATE,s2);(a/APENDING).unlink();case('stale-pending-anchor-refused')
 k2=keys(p,a,2,((1,1,'A'),(2,1,'B')));a3=anchor(p,a,4,k2,s2);update(p,a,k2,a3)
 private_file(p/KEYRING,kr);invoke(p,a,'status');private_file(p/KEYRING,k2);case('keyring-only-rollback-detected')
 for q in (p/STATE,p/KEYRING,a/ANCHOR):
  b=q.read_bytes();q.unlink();invoke(p,a,'status');private_file(q,b);case('missing-committed-'+q.name)
 for q in (p/STATE,p/KEYRING,a/ANCHOR):
  b=q.read_bytes();q.chmod(0o644);invoke(p,a,'status');q.chmod(0o600)
  q.unlink();out=base/'outside-record';private_file(out,b);q.symlink_to(out);invoke(p,a,'status');q.unlink();os.link(out,q);invoke(p,a,'status');q.unlink();out.unlink();private_file(q,b);case('unsafe-committed-mode-link-'+q.name)
 # Genuine two-directory replay remains outside threat boundary (do not claim hardware monotonicity).
 statuses(p,a,k2,a3,s2)
def crash_tests(base):
 probe_dir=base/'probes';probe_dir.mkdir()
 def getprobe(point):
  q=probe_dir/point
  if not q.exists():q.write_bytes(layout(point));q.chmod(0o755)
  return q
 for point in (*KR_MARKS,*AN_MARKS):
  p,a=newpair(base,'boot-'+point)
  kr=keys(p,a);an=anchor(p,a,1,kr)
  probe(p,a,getprobe(point),'keyring-bootstrap',kr+an)
  committed=(p/KEYRING).exists()
  if committed:
   statuses(p,a,kr,an)
   k2=keys(p,a,2,((1,1,'A'),(2,1,'B')));a2=anchor(p,a,2,k2);update(p,a,k2,a2);statuses(p,a,k2,a2)
  else:
   statuses(p,a,EMPTY,EMPTY);boot(p,a,kr,an);statuses(p,a,kr,an)
  case('SIGKILL-bootstrap-'+point)
 for point in (*STATE_MARKS,*SA_MARKS):
  p,a=newpair(base,'state-'+point,(1,2));kr,an=boot(p,a)
  s1=state(p,1,1);a1=anchor(p,a,2,kr,s1);transition(p,a,'activate',s1,a1)
  s2=state(p,2,2,1);a2=anchor(p,a,3,kr,s2)
  probe(p,a,getprobe(point),'upgrade',s2+a2)
  committed=(p/STATE).read_bytes()==s2
  if committed:
   statuses(p,a,kr,a2,s2)
   s3=state(p,3,1);a3=anchor(p,a,4,kr,s3);transition(p,a,'rollback',s3,a3);statuses(p,a,kr,a3,s3)
  else:
   statuses(p,a,kr,a1,s1);transition(p,a,'upgrade',s2,a2);statuses(p,a,kr,a2,s2)
  assert not (p/PENDING).exists() and not (a/APENDING).exists()
  case('SIGKILL-state-'+point)
 for point in (*KR_MARKS,*AN_MARKS):
  p,a=newpair(base,'update-'+point,(2,));kr,an=boot(p,a);s1=state(p,1,2);a1=anchor(p,a,2,kr,s1);transition(p,a,'activate',s1,a1)
  k2=keys(p,a,2,((1,1,'A'),(2,1,'B')));a2=anchor(p,a,3,k2,s1)
  probe(p,a,getprobe(point),'keyring-update',k2+a2)
  if (p/KEYRING).read_bytes()==k2:
   statuses(p,a,k2,a2,s1);k3=keys(p,a,3,((1,1,'A'),(2,1,'B'),(3,1,'C')));a3=anchor(p,a,4,k3,s1);update(p,a,k3,a3);statuses(p,a,k3,a3,s1)
  else:
   statuses(p,a,kr,a1,s1);update(p,a,k2,a2);statuses(p,a,k2,a2,s1)
  assert not (p/KPENDING).exists() and not (a/APENDING).exists()
  case('SIGKILL-keyring-update-'+point)
 for point in FAILS:
  is_state=point in ('fail-file-sync','fail-parent-sync','fail-state-anchor-file-sync','fail-state-anchor-parent-sync')
  p,a=newpair(base,point,(2,) if is_state else ());kr,an=boot(p,a)
  if is_state:
   s=state(p,1,2);a2=anchor(p,a,2,kr,s)
   invoke(p,a,'activate',s+a2,exe=getprobe(point))
   if (p/STATE).exists():
    statuses(p,a,kr,a2,s);s2=state(p,2,0);a3=anchor(p,a,3,kr,s2);transition(p,a,'rollback',s2,a3);statuses(p,a,kr,a3,s2)
   else:statuses(p,a,kr,an);transition(p,a,'activate',s,a2);statuses(p,a,kr,a2,s)
  else:
   k2=keys(p,a,2,((1,1,'A'),(2,1,'B')));a2=anchor(p,a,2,k2)
   invoke(p,a,'keyring-update',k2+a2,exe=getprobe(point))
   if (p/KEYRING).read_bytes()==k2:
    statuses(p,a,k2,a2);k3=keys(p,a,3,((1,1,'A'),(2,1,'B')));a3=anchor(p,a,3,k3);update(p,a,k3,a3);statuses(p,a,k3,a3)
   else:statuses(p,a,kr,an);update(p,a,k2,a2);statuses(p,a,k2,a2)
  case('injected-'+point)
def domain_isolation(base):
 import importlib.util
 spec=importlib.util.spec_from_file_location('old_oracle',ROOT/'r29d/oracle.py');o=importlib.util.module_from_spec(spec);spec.loader.exec_module(o)
 assert O.ROOT_PUBKEY!=o.ROOT_PUBKEY
 assert hashlib.sha256(OLD.read_bytes()).hexdigest()=='7e309f7118d722865ace6f90423417b4781462209ec806ba851554ec7f067af4'
 p,a=newpair(base,'coexisting',(1,2));ok=o.keyring_record(p,a,1,[(1,1,o.release_public('A'))]);oa=o.anchor_record(p,a,1,ok)
 invoke(p,a,'keyring-bootstrap',ok+oa,ok,exe=OLD)
 # Old domain profile id 2 means RC2, new domain profile id 1 means RC2.
 st=(p/A.DEST).stat();oslot=struct.pack('<QQQ',2,st.st_dev,st.st_ino)+bytes.fromhex(A.CHASH)
 os1=o.state_record(p,1,1,o.release_signer('A'),oslot);oa1=o.anchor_record(p,a,2,ok,state=os1)
 invoke(p,a,'activate',os1+oa1,os1,exe=OLD);invoke(p,a,'status',want=os1,exe=OLD)
 old_names=[(p/'.pz-dbes-keyring-v1',ok),(p/'.pz-dbes-active-v1',os1),(a/'.pz-dbes-anchor-v1',oa1)]
 statuses(p,a,EMPTY,EMPTY);kr,an=boot(p,a);s=state(p,1,2);a2=anchor(p,a,2,kr,s);transition(p,a,'activate',s,a2);statuses(p,a,kr,a2,s)
 for q,b in old_names:assert q.read_bytes()==b
 invoke(p,a,'status',want=os1,exe=OLD);invoke(p,a,'core-version',want=VERSION,exe=OLD);case('old-and-new-signed-domains-coexist')
 # Copying signed records across the names in either direction does not confer authority.
 for q,old,new in ((p/KEYRING,ok,kr),(p/STATE,os1,s),(a/ANCHOR,oa1,a2)):
  private_file(q,old);invoke(p,a,'status');private_file(q,new);statuses(p,a,kr,a2,s);case('old-record-in-new-domain-'+q.name)
 for (q,b),new in zip(old_names,(kr,s,a2)):
  private_file(q,new);invoke(p,a,'status',exe=OLD);private_file(q,b);invoke(p,a,'status',want=os1,exe=OLD);case('new-record-in-old-domain-'+q.name)
 # Old magic signed with new key still refused; signatures are not substitute for domain separation.
 b=keys(p,a,2,magic=b'PZDBKR03');invoke(p,a,'keyring-update',b+anchor(p,a,3,b,s))
 b=state(p,2,0,magic=b'PZDBAC06');invoke(p,a,'rollback',b+anchor(p,a,3,kr,b))
 b=state(p,2,0);invoke(p,a,'rollback',b+anchor(p,a,3,kr,b,magic=b'PZDBAN02'));case('old-magic-even-with-new-authority-refused')
 statuses(p,a,kr,a2,s);invoke(p,a,'status',want=os1,exe=OLD)
def isolated(base):
 p,a=newpair(base,'isolated',(1,2));kr,an=boot(p,a);s=state(p,1,2);a2=anchor(p,a,2,kr,s);transition(p,a,'activate',s,a2)
 jail=base/'jail';jail.mkdir();shutil.copyfile(TRANS,jail/TRANS.name);(jail/TRANS.name).chmod(0o755)
 libs=['/lib64/ld-linux-x86-64.so.2','/lib/x86_64-linux-gnu/libsodium.so.23','/lib/x86_64-linux-gnu/libc.so.6']
 for path in libs:
  dst=jail/path.lstrip('/');dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dst);dst.chmod(0o755)
 assert not (jail/'proc').exists() and not (jail/'etc').exists()
 # Real standalone user namespace chroot with manager + only installed declared dynamic libraries;
 # FD3/FD4 pass authority over parent/anchor outside the empty chroot.
 def iso(cmd,data,want):
  fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY)
  try:
   assert (fd,ad)==(3,4)
   z=sp.run(['unshare','-Urnpf','--kill-child','chroot',str(jail),'/'+TRANS.name,cmd],input=data,capture_output=True,pass_fds=(fd,ad),env=ENV,timeout=40)
   assert (z.returncode,z.stdout,z.stderr)==(0,want,b''),(cmd,z.returncode,z.stderr,z.stdout[:100])
  finally:os.close(ad);os.close(fd)
 iso('status',b'',s);case('isolated-signed-status')
 iso('keyring-status',b'',kr);iso('anchor-status',b'',a2);case('isolated-root-signatures')
 root=p/C.DEST/'legacy-rc2';sample=(root/'r27a/fixtures/v2.elf').read_bytes();expected=sp.run([root/'r25g/pz-core','inspect'],input=sample,capture_output=True,check=True).stdout
 for cmd,data,want in [('core-version',b'',VERSION),('core-catalog',b'',(root/'r25g/manifest.json').read_bytes()),('core-build',(root/'r25g/fixtures/forward.pzir').read_bytes(),(root/'r25g/fixtures/streamdigest-v2.elf').read_bytes()),('core-inspect',sample,expected)]:
  iso(cmd,data,want);case('isolated-sealed-'+cmd)
 s2=state(p,2,0);a3=anchor(p,a,3,kr,s2);iso('rollback',s2+a3,s2);statuses(p,a,kr,a3,s2);case('isolated-authenticated-deactivation')
def authority_and_pending(base):
 p,a=newpair(base,'authority',(1,2));kr,an=boot(p,a)
 s1=state(p,1,1);a1=anchor(p,a,2,kr,s1);transition(p,a,'activate',s1,a1)
 s2=state(p,2,2,1);a2=anchor(p,a,3,kr,s2);req=s2+a2
 original=snapshot(p,a)
 for root in (p,a):
  root.chmod(0o755);invoke(p,a,'status');invoke(p,a,'upgrade',req);root.chmod(0o700);assert snapshot(p,a)==original;case('authority-mode-'+root.name)
 invoke(p,p,'status');case('same-parent-anchor-refused')
 invoke(p,a,'unknown');invoke(p,a,'status',args=('extra',));case('selector-framing')
 for root in (p,a):
  fd=os.open(root,os.O_DIRECTORY);lock=fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10);os.close(fd);fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:invoke(p,a,'status');invoke(p,a,'upgrade',req);assert snapshot(p,a)==original
  finally:os.close(lock)
  case('authority-lock-'+root.name)
 invoke(p,a,'status',want=s1,pre=lambda:deny(74,316,263,258,91));assert snapshot(p,a)==original;case('read-only-status-native-syscall-filter')
 # Unrelated or unsafe pending state/anchor cannot be overwritten by a valid request.
 for root,n,cmd,data,lim in ((p,PENDING,'upgrade',req,216),(a,APENDING,'upgrade',req,192),(p,KPENDING,'keyring-update',keys(p,a,2,((1,1,'A'),(2,1,'B')))+anchor(p,a,3,keys(p,a,2,((1,1,'A'),(2,1,'B'))),s1),304)):
  q=root/n
  for typ in ('symlink','directory','hardlink','wrongmode','oversize'):
   other=base/'pending-outside';private_file(other,b'dont touch')
   if typ=='symlink':q.symlink_to(other)
   elif typ=='directory':q.mkdir()
   elif typ=='hardlink':os.link(other,q)
   elif typ=='wrongmode':q.write_bytes(b'x');q.chmod(0o644)
   else:private_file(q,b'x'*(lim+1))
   before=snapshot(p,a);invoke(p,a,cmd,data);assert snapshot(p,a)==before and other.read_bytes()==b'dont touch'
   if typ=='directory':q.rmdir()
   else:q.unlink()
   other.unlink();case(n+'-unsafe-'+typ)
 # Authenticated exact next command can clean ordinary bounded stale pending state.
 private_file(p/PENDING,b'partial');private_file(a/APENDING,b'partial')
 transition(p,a,'upgrade',s2,a2);statuses(p,a,kr,a2,s2);assert not (p/PENDING).exists() and not (a/APENDING).exists();case('bounded-stale-pending-cleaned-after-authentication')
 # Previous release missing or corrupt refuses rollback; no change to signed state.
 s3=state(p,3,1);a3=anchor(p,a,4,kr,s3);root=p/A.DEST;backup=p/'backup';root.rename(backup);invoke(p,a,'rollback',s3+a3);assert (p/STATE).read_bytes()==s2;backup.rename(root)
 q=root/'r25g/pz-core';b=q.read_bytes();q.write_bytes(flip(b,0));invoke(p,a,'rollback',s3+a3);assert (p/STATE).read_bytes()==s2;q.write_bytes(b);case('missing-or-corrupt-previous-refuses-rollback')
 transition(p,a,'rollback',s3,a3);statuses(p,a,kr,a3,s3)
 # Validly signed stale state replay rejected even with a fresh anchor.
 invoke(p,a,'activate',s1+anchor(p,a,5,kr,s1));case('state-generation-replay-new-anchor-refused')
def main(out):
 with tempfile.TemporaryDirectory(dir=ROOT,prefix='.r28h-test-') as td:
  base=pathlib.Path(td)
  for f in (smoke,mutations,tree_faults,freshness,authority_and_pending,crash_tests,domain_isolation,isolated):
   f(base);print(f.__name__,len(ROWS),'cumulative groups',flush=True)
 with pathlib.Path(out).open('w',newline='') as f:csv.writer(f).writerows([('case','result'),*ROWS])
 print(len(ROWS),'native authenticated lifecycle case groups passed')
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else R/'cases.csv')
