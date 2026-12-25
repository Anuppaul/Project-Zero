"""External transaction/recovery functional, authority and lifecycle checks."""
import csv,fcntl,hashlib,os,pathlib,re,shutil,stat,struct,subprocess as sp,sys,tempfile
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
import importlib.util
spec=importlib.util.spec_from_file_location('_kh_test',ROOT/'r23kh/test.py');K=importlib.util.module_from_spec(spec);spec.loader.exec_module(K)
PACK,FILES,DIRS,inspect,tree,NAME=(K.PACK,K.FILES,K.DIRS,K.inspect,K.tree,K.NAME)
NATIVE=R/'sync-stage-native';WORK='.pz-ki-work';MARK='.pz-ki-owner'
QNAME=re.compile(rb'\.pz-ki-quarantine-[0-9a-f]{32}\n\Z')
def invoke(parent,op='create',data=PACK,exe=NATIVE,fd=None,stdout=sp.PIPE,args=None,pre=None,root=None):
 own=fd is None
 if own:fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
 opened=None
 try:
  try:os.fstat(3)
  except OSError:opened=os.open('/dev/null',os.O_RDONLY);assert opened==3
  with tempfile.TemporaryFile() as f:
   f.write(data);f.seek(0)
   def setup():
    os.dup2(fd,3,inheritable=True)
    if pre:pre()
   cmd=[exe,*(args if args is not None else [op])]
   if root:cmd=['/usr/bin/unshare','-Ur','/usr/sbin/chroot',str(root),*cmd]
   return sp.run(cmd,stdin=f,stdout=stdout,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=setup,env={'PATH':'','LC_ALL':'C'},timeout=35)
 finally:
  if own:os.close(fd)
  if opened is not None:os.close(opened)
def good(p,parent):
 assert p.returncode==0 and not p.stderr and NAME.fullmatch(p.stdout),(p.returncode,p.stdout,p.stderr)
 r=parent/p.stdout.strip().decode();inspect(r);assert not (parent/WORK).exists()
 return r
def refused(p):assert (p.returncode,p.stdout,p.stderr)==(1,b'',b''),(p.returncode,p.stdout,p.stderr)
def marker(parent):
 w=parent/WORK;b=(w/MARK).read_bytes();s=parent.stat();t=w.stat()
 assert len(b)==64 and struct.unpack('<8sQQQQ16sQ',b)==(b'PZKI001\0',s.st_dev,s.st_ino,t.st_dev,t.st_ino,b[40:56],0)
 assert stat.S_IMODE((w/MARK).stat().st_mode)==0o600
 return b
def quarantine(parent):
 b=marker(parent);before=tree(parent/WORK);p=invoke(parent,'recover',b'')
 assert p.returncode==0 and not p.stderr and QNAME.fullmatch(p.stdout),(p.returncode,p.stdout,p.stderr)
 q=parent/p.stdout.strip().decode();assert q.name=='.pz-ki-quarantine-'+b[40:56].hex() and not (parent/WORK).exists() and tree(q)==before
 return q
def main(out):
 rows=[]
 def ok(label,c=True):assert c,label;rows.append((label,'pass'))
 with tempfile.TemporaryDirectory() as d:
  parent=pathlib.Path(d);(parent/'sentinel').write_bytes(b'preserve');old=parent/('.pz-stage-'+'0'*32);old.mkdir(mode=0o700);(old/'unknown').write_bytes(b'old')
  (parent/'.pz-active').write_bytes(b'active-fixture');(parent/'.pz-active.pending').write_bytes(b'pending-fixture');before=tree(parent)
  for i in range(6):
   r=good(invoke(parent),parent);ok('complete exact stage');shutil.rmtree(r);ok('preexisting/active unchanged',tree(parent)==before)
  p=invoke(parent,'recover',b'');ok('clean recovery',(p.returncode,p.stdout,p.stderr)==(0,b'clean\n',b'') and tree(parent)==before)
  # Invalid signed input must not publish; explicit recovery preserves exact workspace marker.
  for i in (0,48,192,255,256,10372,51384,56261,len(PACK)-1):
   b=PACK[:i]+bytes([PACK[i]^1])+PACK[i+1:];refused(invoke(parent,data=b))
   ok('invalid record no stage',set(x.name for x in (parent/WORK).iterdir())=={MARK})
   q=quarantine(parent);ok('refusal workspace quarantine');shutil.rmtree(q);ok('preexisting unchanged after recovery',tree(parent)==before)
  for b in (b'',PACK[:-1],PACK+b'X'):
   refused(invoke(parent,data=b));q=quarantine(parent);shutil.rmtree(q);ok('invalid length recovered',tree(parent)==before)
  # Unmarked or malformed workspace is refused and left untouched.
  w=parent/WORK;w.mkdir(mode=0o700);(w/'unknown').write_bytes(b'must not delete');snap=tree(parent)
  refused(invoke(parent));refused(invoke(parent,'recover',b''));ok('unmarked unknown preserved',tree(parent)==snap);shutil.rmtree(w)
  w.symlink_to(old,target_is_directory=True);snap=tree(parent);refused(invoke(parent,'recover',b''));refused(invoke(parent));ok('symlink workspace preserved',tree(parent)==snap);w.unlink()
  for mutate in ('magic','parent-dev','parent-ino','work-dev','work-ino','reserved','length','mode','hardlink','symlink','workspace-mode'):
   refused(invoke(parent,data=b''));p=w/MARK;b=marker(parent)
   if mutate in ('magic','parent-dev','parent-ino','work-dev','work-ino','reserved'):
    at={'magic':0,'parent-dev':8,'parent-ino':16,'work-dev':24,'work-ino':32,'reserved':56}[mutate];p.write_bytes(b[:at]+bytes([b[at]^1])+b[at+1:])
   elif mutate=='length':p.write_bytes(b[:-1])
   elif mutate=='mode':p.chmod(0o644)
   elif mutate=='hardlink':os.link(p,parent/'linked-marker')
   elif mutate=='symlink':p.unlink();p.symlink_to(parent/'sentinel')
   elif mutate=='workspace-mode':w.chmod(0o755)
   snap=tree(parent);refused(invoke(parent,'recover',b''));ok('invalid marker '+mutate,tree(parent)==snap)
   shutil.rmtree(w);(parent/'linked-marker').unlink(missing_ok=True)
  # Root identity substitution: old marker moved into different owned directory.
  refused(invoke(parent,data=b''));oldwork=parent/'moved-work';w.rename(oldwork);w.mkdir(mode=0o700);shutil.copy2(oldwork/MARK,w/MARK);snap=tree(parent)
  refused(invoke(parent,'recover',b''));ok('stale inode marker refused',tree(parent)==snap);shutil.rmtree(w);shutil.rmtree(oldwork)
  # Marked workspace with unknown contents must be preserved wholesale, not purged.
  refused(invoke(parent,data=b''));(w/'unknown').write_bytes(b'user data');(w/'link').symlink_to(parent/'sentinel')
  q=quarantine(parent);ok('marked unknown preserved', (q/'unknown').read_bytes()==b'user data' and (q/'link').is_symlink());shutil.rmtree(q)
  # Quarantine name collision never overwrites preexisting data.
  refused(invoke(parent,data=b''));b=marker(parent);collision=parent/('.pz-ki-quarantine-'+b[40:56].hex());collision.mkdir();(collision/'keep').write_bytes(b'collision');snap=tree(parent)
  refused(invoke(parent,'recover',b''));ok('quarantine collision preserved',tree(parent)==snap);shutil.rmtree(collision);q=quarantine(parent);shutil.rmtree(q)
  # KD-style exclusive/shared directory lock must refuse all KI operations while live.
  fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
  try:
   for lock in (fcntl.LOCK_EX,fcntl.LOCK_SH):
    fcntl.flock(fd,lock|fcntl.LOCK_NB);snap=tree(parent);refused(invoke(parent));refused(invoke(parent,'recover',b''));ok('busy lock preserved',tree(parent)==snap);fcntl.flock(fd,fcntl.LOCK_UN)
  finally:os.close(fd)
  for args in ([],['unknown'],['create','extra'],['recover','extra'],['creat'],['recoverx']):
   refused(invoke(parent,args=args));ok('invalid args',tree(parent)==before)
  parent.chmod(0o755);refused(invoke(parent));refused(invoke(parent,'recover',b''));parent.chmod(0o700);ok('parent perms refusal',tree(parent)==before)
  with tempfile.TemporaryFile() as f:refused(invoke(parent,fd=f.fileno()));ok('regular parent FD refused',tree(parent)==before)
  fd=os.open(parent,os.O_PATH|os.O_DIRECTORY)
  try:r=good(invoke(parent,fd=fd),parent);shutil.rmtree(r);ok('O_PATH authority',tree(parent)==before)
  finally:os.close(fd)
  # Actual stdout ENOSPC: complete private stage retained, no active update.
  with open('/dev/full','wb') as full:
   p=invoke(parent,stdout=full);ok('ack error exit 1',p.returncode==1 and p.stderr==b'')
  stages=[x for x in parent.iterdir() if x.name.startswith('.pz-stage-') and x!=old];assert len(stages)==1;inspect(stages[0]);shutil.rmtree(stages[0]);ok('uncertain acknowledgement no rollback',tree(parent)==before)
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','result'));w.writerows(rows)
 print(len(rows),'transaction/recovery assertions passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
