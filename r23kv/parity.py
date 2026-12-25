"""Four-way acceptance, compatible recovery, real no-procfs chroot and authority denials."""
from test import *
from authority import install
from fault import start,stopped
from layout import layout
import signal
LEGACY=ROOT/'r23ki/sync-stage-native'
def main(out,base):
 rows=[]
 def ok(label,impl):rows.append((label,impl,'pass'))
 def clean(p,exe=NATIVE,**kw):
  r=invoke(p,'recover',b'',exe=exe,**kw);assert (r.returncode,r.stdout,r.stderr)==(0,b'clean\n',b'')
 def recover(p,exe=NATIVE,**kw):
  b=marker(p);snap=tree(p/WORK);r=invoke(p,'recover',b'',exe=exe,**kw);assert (r.returncode,r.stdout,r.stderr)==(0,b'.pz-ki-quarantine-'+b[40:56].hex().encode()+b'\n',b''),(r.returncode,r.stdout,r.stderr)
  q=p/r.stdout.strip().decode();assert tree(q)==snap and not (p/WORK).exists();shutil.rmtree(q)
 exes={'KI':LEGACY,'KV':NATIVE,'C-O0':base/'sync-c-O0','C-O3':base/'sync-c-O3'}
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);p=t/'parent';p.mkdir(mode=0o700);(p/'sentinel').write_bytes(b'KEEP');(p/'.pz-active').write_bytes(b'active');before=tree(p)
  for label,exe in exes.items():
   for i in range(3):shutil.rmtree(good(invoke(p,exe=exe),p));assert tree(p)==before;ok('healthy '+str(i),label)
   clean(p,exe);ok('clean',label)
   for idx in (0,192,256,len(PACK)-1):
    bad=PACK[:idx]+bytes([PACK[idx]^1])+PACK[idx+1:];refused(invoke(p,data=bad,exe=exe));assert set(x.name for x in (p/WORK).iterdir())=={MARK};recover(p,exe);assert tree(p)==before;ok('bad record '+str(idx),label)
   for bad in (b'',PACK[:-1],PACK+b'x'):
    refused(invoke(p,data=bad,exe=exe));recover(p,exe);assert tree(p)==before;ok('bad length '+str(len(bad)),label)
   # Compatibility: every producer's marker accepted by every consumer.
   for consumer,other in exes.items():
    refused(invoke(p,data=b'',exe=exe));(p/WORK/'foreign').write_bytes(b'preserve');recover(p,other);assert tree(p)==before;ok('cross recovery '+consumer,label)
   fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
   try:
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);refused(invoke(p,exe=exe));refused(invoke(p,'recover',b'',exe=exe));assert tree(p)==before;ok('lock contention',label)
   finally:os.close(fd)
   with open('/dev/full','wb') as f:r=invoke(p,exe=exe,stdout=f);assert r.returncode==1 and not r.stderr
   stages=list(p.glob('.pz-stage-*'));assert len(stages)==1;inspect(stages[0]);shutil.rmtree(stages[0]);assert tree(p)==before;ok('ack ENOSPC retains synchronized stage',label)
  # Production seed identical and fully sealed in a distinct test-only stop probe.
  e=t/'probe';e.write_bytes(layout('seed-sealed'));e.chmod(0o755);proc=start(p,e)
  try:
   stopped(proc);fds=[]
   for fd in pathlib.Path(f'/proc/{proc.pid}/fd').iterdir():
    if 'memfd:pz-kv-ku' in os.readlink(fd):
     with fd.open('rb') as f:assert fcntl.fcntl(f,1034)==63 and f.read()==(ROOT/'r23ku/stage-native').read_bytes()
     fds.append(fd)
   assert len(fds)==1;os.kill(proc.pid,signal.SIGCONT);o,e=proc.communicate(timeout=30);shutil.rmtree(good(sp.CompletedProcess([],proc.returncode,o,e),p));assert tree(p)==before;ok('exact sealed KU child','KV probe')
  finally:
   if proc.poll() is None:proc.kill();proc.communicate()
  # Real syscall denial, not synthetic return codes.
  shutil.rmtree(good(invoke(p,pre=lambda:install((81,))),p));assert tree(p)==before;ok('fchdir denied success','KV')
  refused(invoke(p,exe=LEGACY,pre=lambda:install((81,))));recover(p);assert tree(p)==before;ok('fchdir denied refusal','KI')
  for n in (74,316,437,319,322,47):
   refused(invoke(p,pre=lambda:install((n,))));assert not list(p.glob('.pz-stage-*'));recover(p);assert tree(p)==before;ok('deny syscall '+str(n),'KV')
  # No-procfs minimal chroot; C and native all use same exact provisioned libraries.
  jail=t/'jail';jail.mkdir(mode=0o700);jp=jail/'parent';jp.mkdir(mode=0o700)
  shutil.copy2(NATIVE,jail/'kv')
  refused(invoke(jp,exe='/kv',root=jail));recover(jp,'/kv',root=jail);assert not list(jp.iterdir());ok('no signature libraries refusal/recovery','KV')
  for source in ('/lib64/ld-linux-x86-64.so.2','/lib/x86_64-linux-gnu/libc.so.6','/lib/x86_64-linux-gnu/libsodium.so.23'):
   q=jail/source.lstrip('/');q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,q)
  for label,exe in exes.items():
   shutil.copy2(exe,jail/label);command='/'+label
   r=invoke(jp,exe=command,root=jail)
   if label=='KI':refused(r);recover(jp,command,root=jail);ok('no-procfs refusal/recovery',label)
   else:shutil.rmtree(good(r,jp));ok('no-procfs exact synchronized stage',label)
   refused(invoke(jp,data=b'',exe=command,root=jail));recover(jp,command,root=jail);clean(jp,command,root=jail);assert not list(jp.iterdir());ok('no-procfs invalid record recovery',label)
  assert not (jail/'proc').exists();ok('no procfs directory','fixture')
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'four-way/authority/chroot groups passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
