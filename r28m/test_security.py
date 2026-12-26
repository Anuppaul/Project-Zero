"""External host adversarial controls, exact sealing and failed publication."""
import csv,fcntl,os,pathlib,shutil,stat,sys,tempfile
from unittest.mock import patch
import author,host_gate
import test_host as T
R,ROOT=T.R,T.ROOT
ROWS=[]
def check(n,v):assert v,n;ROWS.append((n,'PASS'))
def main(output):
 with tempfile.TemporaryDirectory(prefix='.r28m-security-',dir=ROOT) as td:
  base=pathlib.Path(td);T.setup_control(base);c=T.CONTROL;cr=c/T.CONTROL_NAME
  p,a,k,an,s=T.new(base,'managed');j=p/T.C.DEST;out=base/'output';out.mkdir(mode=0o700)
  b=(j/'apps/csv-profile').read_bytes();req=(j/'authoring/csv-profile-v2.pzs').read_bytes()
  args=(out,T.b64(b),T.sha(b))
  author.configure(p,a,c)
  fd=host_gate.sealed_gate()
  try:
   check('sealed-dispatcher-exact',os.pread(fd,host_gate.SIZE+1,0)==T.DISPATCH.read_bytes() and fcntl.fcntl(fd,1034)==63)
   check('sealed-dispatcher-mode-cloexec',stat.S_IMODE(os.fstat(fd).st_mode)==0o500 and not os.get_inheritable(fd))
   try:os.pwrite(fd,b'x',0)
   except PermissionError:check('sealed-dispatcher-write-denied',True)
   else:raise AssertionError('sealed dispatcher writable')
  finally:os.close(fd)
  def free():
   assert author.LEASE.get() is None and host_gate.TX.get() is None
   for d in (c,cr,p,a,j):
    fd=os.open(d,os.O_DIRECTORY)
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    finally:os.close(fd)
  def refuse(n,fn=author.save,args=args):
   x=author.guarded(fn,*args);check(n,not x['ok'] and not list(out.iterdir()));free()
  raw,_,ds,fs=T.bundle()
  for name in fs:
   q=cr/name;v=q.read_bytes();q.write_bytes(bytes([v[0]^1])+v[1:])
   try:refuse('host-member-corruption-'+name)
   finally:q.write_bytes(v)
  for name in ds:
   q=cr/name;mode=stat.S_IMODE(q.stat().st_mode);q.chmod(0o755 if mode==0o700 else 0o700)
   try:
    # Temporary mode invalid prevents the helper's lock checks only
    # when this is the final root; release checked after restoring.
    x=author.guarded(author.save,*args);check('host-directory-mode-'+name,not x['ok'] and not list(out.iterdir()))
   finally:q.chmod(mode)
   free()
  stage=c/T.CONTROL_STAGE;stage.mkdir(mode=0o700)
  try:refuse('host-stage-ambiguity')
  finally:stage.rmdir()
  for d in (c,cr,p,a,j):
   fd=os.open(d,os.O_DIRECTORY)
   try:
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    check('host-external-lock-'+d.name,not author.guarded(author.save,*args)['ok'] and not list(out.iterdir()))
   finally:os.close(fd)
   free()
  # No fallback to installed legacy manager, even with fully valid installation.
  copy=base/'dispatcher';shutil.copyfile(T.DISPATCH,copy);copy.chmod(0o755)
  author.configure(p,a,c,copy)
  original=author.active_run;seen=[]
  def change_after_build(cmd,*a,**kw):
   r=original(cmd,*a,**kw)
   if cmd=='build-v2' and not seen:
    seen.append(1);v=copy.read_bytes();copy.write_bytes(bytes([v[0]^1])+v[1:])
   return r
  with patch.object(author,'active_run',side_effect=change_after_build):
   x=author.build(T.b64(req),2);check('dispatcher-sealed-once-per-operation',x['ok'] and x['image_b64']==T.b64(b) and seen==[1])
  free();refuse('next-transaction-rechecks-disk-dispatcher')
  copy.unlink();copy.symlink_to(T.DISPATCH);refuse('dispatcher-symlink-refused');copy.unlink()
  os.mkfifo(copy,0o600);refuse('dispatcher-fifo-refused');copy.unlink()
  refuse('dispatcher-missing-refused')
  author.configure(p,a,c)
  # Mutate nonselected data between actual native calls, not just at entry.
  q=cr/'README.md';v=q.read_bytes()
  def mutate(cmd,*a,**kw):
   r=original(cmd,*a,**kw)
   if cmd=='build-v2':q.write_bytes(bytes([v[0]^1])+v[1:])
   return r
  try:
   with patch.object(author,'active_run',side_effect=mutate):refuse('between-build-and-inspect-corruption-refused',author.build,(T.b64(req),2))
  finally:q.write_bytes(v)
  def mutate_receive(cmd,*a,**kw):
   r=original(cmd,*a,**kw)
   if cmd=='receive':q.write_bytes(bytes([v[0]^1])+v[1:])
   return r
  try:
   with patch.object(author,'active_run',side_effect=mutate_receive):refuse('after-receive-before-publication-corruption-refused')
  finally:q.write_bytes(v)
  # Rebind a directory after the first actual subprocess; the next
  # subcall must not accept even a freshly copied byte-exact tree.
  moved=base/'old-control'
  def rebind(cmd,*a,**kw):
   r=original(cmd,*a,**kw)
   if cmd=='build-v2':cr.rename(moved);shutil.copytree(moved,cr)
   return r
  try:
   with patch.object(author,'active_run',side_effect=rebind):
    x=author.guarded(author.build,T.b64(req),2);check('control-root-rebound-between-subcalls',not x['ok'])
  finally:
   if moved.exists():shutil.rmtree(cr);moved.rename(cr)
  free()
  # Distinct private control aliases and nested outputs fail closed.
  author.configure(p,a,p);refuse('control-managed-alias')
  author.configure(p,a,c);nested=c/'nested';nested.mkdir(mode=0o700)
  try:refuse('nested-control-output-refused',author.save,(nested,T.b64(b),T.sha(b)));check('nested-output-no-residue',not list(nested.iterdir()))
  finally:nested.rmdir()
  try:host_gate.run(p,a,'inspect',b)
  except host_gate.GateError:check('raw-call-without-transaction-refused',True)
  else:raise AssertionError('raw call accepted')
  with host_gate.lease(p,a) as (pd,ad,snap):
   try:host_gate.run(pd,ad,'transition-rollback',b)
   except host_gate.GateError:check('non-author-selector-refused',True)
   else:raise AssertionError('non-author selector accepted')
   try:host_gate.run(pd,ad,'receive',b)
   except host_gate.GateError:check('missing-output-selector-refused',True)
   else:raise AssertionError('missing output accepted')
   try:host_gate.run(ad,pd,'inspect',b)
   except host_gate.GateError:check('subcall-authority-substitution-refused',True)
   else:raise AssertionError('mismatched authority accepted')
   try:
    with host_gate.lease(p,a):pass
   except host_gate.GateError:check('nested-host-lease-refused',True)
   else:raise AssertionError('nested lease accepted')
  free()
  x=author.save(*args);q=out/(T.sha(b)+'.elf');check('restored-exact-save',x['ok'] and q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600);q.unlink()
  T.H.check_tree(p,1);T.H.check_tree(p,2);free();check('all-payload-trees-unchanged',True)
 with output.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','status']);w.writerows(ROWS)
 print(len(ROWS),'security case groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
