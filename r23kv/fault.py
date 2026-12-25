"""External real SIGKILL trials at separate deterministic native checkpoints."""
import csv,ctypes,os,pathlib,shutil,signal,subprocess as sp,sys,tempfile,time
from layout import layout
from test import PACK,NATIVE,WORK,MARK,QNAME,NAME,invoke,good,refused,marker,quarantine,tree,inspect
R=pathlib.Path(__file__).resolve().parent
def stopped(p):
 end=time.monotonic()+8
 while time.monotonic()<end:
  if 'State:\tT' in pathlib.Path(f'/proc/{p.pid}/status').read_text():return
  assert p.poll() is None;time.sleep(.002)
 raise AssertionError('checkpoint not observed')
def start(parent,exe,op='create',data=PACK):
 fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY);f=tempfile.TemporaryFile()
 try:
  f.write(data);f.seek(0)
  return sp.Popen([exe,op],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,preexec_fn=lambda:os.dup2(fd,3,inheritable=True),pass_fds=tuple({3,fd}))
 finally:os.close(fd);f.close()
def actual_parent_death(parent):
 lib=ctypes.CDLL(None,use_errno=True);assert lib.prctl(36,1,0,0,0)==0
 fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
 try:p=sp.Popen([NATIVE,'create'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,preexec_fn=lambda:os.dup2(fd,3,inheritable=True),pass_fds=tuple({3,fd}))
 finally:os.close(fd)
 try:
  until=time.monotonic()+4;child=None
  while time.monotonic()<until:
   for x in pathlib.Path('/proc').iterdir():
    if x.name.isdecimal():
     try:
      if f'PPid:\t{p.pid}\n' in (x/'status').read_text() and 'memfd:pz-kv-ku ' in os.readlink(x/'exe'):child=int(x.name);break
     except (FileNotFoundError,PermissionError):pass
   if child is not None:break
   assert p.poll() is None;time.sleep(.002)
  assert child is not None
  os.kill(p.pid,signal.SIGKILL);assert p.wait(timeout=3)==-9
  end=time.monotonic()+4;statuses={}
  # Input writer remains open, observe orphan direct child termination.
  while time.monotonic()<end:
   try:
    pid,st=os.waitpid(-1,os.WNOHANG)
    if pid:statuses[pid]=os.waitstatus_to_exitcode(st);continue
   except ChildProcessError:break
   time.sleep(.005)
  assert statuses.get(child)==-9,statuses
  p.stdin.close();p.stdin=None;assert p.stdout.read()==b'' and p.stderr.read()==b'';p.stdout.close();p.stderr.close()
  q=quarantine(parent);shutil.rmtree(q)
 finally:
  if p.poll() is None:p.kill();p.communicate()
def main(out):
 rows=[]
 with tempfile.TemporaryDirectory() as td,tempfile.TemporaryDirectory() as pd:
  parent=pathlib.Path(td);probes=pathlib.Path(pd);(parent/'sentinel').write_bytes(b'preserve')
  active=parent/('.pz-stage-'+'0'*32);active.mkdir(mode=0o700);(active/'keep').write_bytes(b'old')
  (parent/'.pz-active').write_bytes(b'pointer fixture');before=tree(parent)
  def build(label):
   p=probes/label;p.write_bytes(layout(label));p.chmod(0o755);return p
  stages=['work-created','marker-written','marker-durable','child-complete',*[f'file-{i}' for i in range(1,34)],*[f'dir-{i}' for i in range(8,0,-1)],'stage-synced','work-synced','stage-renamed','source-synced','destination-synced','retired','retired-synced','marker-removed','retired-removed']
  for label in stages:
   p=start(parent,build(label))
   try:
    stopped(p);os.kill(p.pid,signal.SIGKILL);o,e=p.communicate(timeout=5);assert (p.returncode,o,e)==(-9,b'',b'')
    # Copy the exact observed top-level stage status before recovery.
    stages_now=[x for x in parent.iterdir() if NAME.fullmatch((x.name+'\n').encode()) and x!=active]
    post=label in ('stage-renamed','source-synced','destination-synced','retired','retired-synced','marker-removed','retired-removed')
    assert len(stages_now)==int(post),(label,stages_now)
    if post:inspect(stages_now[0])
    if label=='work-created':
     snap=tree(parent);refused(invoke(parent,'recover',b''));assert tree(parent)==snap;shutil.rmtree(parent/WORK);recovery='ambiguous preserved'
    elif (parent/WORK).exists():
     q=quarantine(parent);shutil.rmtree(q);recovery='quarantined'
    else:
     rr=invoke(parent,'recover',b'');assert (rr.returncode,rr.stdout,rr.stderr)==(0,b'clean\n',b'');recovery='clean; retired if present preserved'
    if post:inspect(stages_now[0]);shutil.rmtree(stages_now[0])
    for r in parent.glob('.pz-ki-retired-*'):shutil.rmtree(r)
    assert tree(parent)==before,(label,tree(parent))
    rows.append((label,'test-only checkpoint + actual SIGKILL',int(post),recovery))
   finally:
    if p.poll() is None:p.kill();p.communicate()
  # Recovery interrupted after atomic rename or parent fsync; no recursive deletion.
  for label in ('recovery-renamed','recovery-synced'):
   refused(invoke(parent,data=b''));(parent/WORK/'unknown').write_bytes(b'keep');b=marker(parent);snap=tree(parent/WORK)
   p=start(parent,build(label),'recover',b'')
   try:
    stopped(p);os.kill(p.pid,signal.SIGKILL);o,e=p.communicate(timeout=5);assert (p.returncode,o,e)==(-9,b'',b'')
    q=parent/('.pz-ki-quarantine-'+b[40:56].hex());assert tree(q)==snap and not (parent/WORK).exists()
    r=invoke(parent,'recover',b'');assert (r.returncode,r.stdout,r.stderr)==(0,b'clean\n',b'');shutil.rmtree(q);assert tree(parent)==before
    rows.append((label,'test-only checkpoint + actual SIGKILL',0,'quarantine intact'))
   finally:
    if p.poll() is None:p.kill();p.communicate()
  # No-replace stage collision at exact boundary; parent holds lock but external fixture inserts deliberate conflict.
  p=start(parent,build('work-synced'))
  try:
   stopped(p);stage=next(x for x in (parent/WORK).iterdir() if x.name.startswith('.pz-stage-'))
   collision=parent/stage.name;collision.mkdir();(collision/'foreign').write_bytes(b'unchanged')
   os.kill(p.pid,signal.SIGCONT);o,e=p.communicate(timeout=10);assert (p.returncode,o,e)==(1,b'',b'') and (collision/'foreign').read_bytes()==b'unchanged'
   q=quarantine(parent);assert (q/stage.name).is_dir();shutil.rmtree(q);shutil.rmtree(collision);assert tree(parent)==before
   rows.append(('stage name collision','test-only checkpoint + actual RENAME_NOREPLACE refusal',0,'foreign intact'))
  finally:
   if p.poll() is None:p.kill();p.communicate()
  p=start(parent,build('destination-synced'))
  try:
   stopped(p);b=marker(parent);collision=parent/('.pz-ki-retired-'+b[40:56].hex());collision.mkdir();(collision/'foreign').write_bytes(b'unchanged')
   os.kill(p.pid,signal.SIGCONT);o,e=p.communicate(timeout=10);assert (p.returncode,o,e)==(1,b'',b'') and (collision/'foreign').read_bytes()==b'unchanged'
   q=quarantine(parent);shutil.rmtree(q);shutil.rmtree(collision)
   created=[x for x in parent.glob('.pz-stage-*') if x!=active];assert len(created)==1;inspect(created[0]);shutil.rmtree(created[0]);assert tree(parent)==before
   rows.append(('retired name collision','test-only checkpoint + actual RENAME_NOREPLACE refusal',1,'foreign intact'))
  finally:
   if p.poll() is None:p.kill();p.communicate()
  actual_parent_death(parent);assert tree(parent)==before;rows.append(('production parent death during KU','actual SIGKILL, direct orphan SIGKILL reaped',0,'quarantined'))
  # Actual partial KU write: test-only child instrumentation stops after first byte.
  p=start(parent,build('child-partial'))
  try:
   child=None;end=time.monotonic()+5
   while time.monotonic()<end:
    for x in pathlib.Path('/proc').iterdir():
     if x.name.isdecimal():
      try:
       st=(x/'status').read_text()
       if f'PPid:\t{p.pid}\n' in st and 'State:\tT' in st:child=int(x.name);break
      except (FileNotFoundError,PermissionError):pass
    if child is not None:break
    assert p.poll() is None;time.sleep(.002)
   assert child is not None
   partial=next(x for x in (parent/WORK).iterdir() if x.name.startswith('.pz-stage-'))
   assert (partial/'profile/ABI.md').stat().st_size==1 and len([x for x in partial.rglob('*') if x.is_file()])==1
   snap=tree(parent/WORK);os.kill(p.pid,signal.SIGKILL);assert p.wait(timeout=3)==-9
   until=time.monotonic()+3
   while time.monotonic()<until:
    pid,status=os.waitpid(child,os.WNOHANG)
    if pid:assert os.waitstatus_to_exitcode(status)==-9;break
    time.sleep(.005)
   else:raise AssertionError('partial child not killed')
   o,e=p.communicate(timeout=5);assert not o and not e
   q=quarantine(parent);assert tree(q)==snap;shutil.rmtree(q);assert tree(parent)==before
   rows.append(('test-only KU partial file + parent death','actual one-byte file and SIGKILL, orphan reaped',0,'exact partial tree quarantined'))
  finally:
   if p.poll() is None:p.kill();p.communicate()
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('checkpoint','trial','top_level_stage_before_recovery','recovery'));w.writerows(rows)
 print(len(rows),'interruption/no-replace trials passed; production death and separate probe kills labeled')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
