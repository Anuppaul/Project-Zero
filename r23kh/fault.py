"""External failure checkpoints; actual stage cleanup and residual handling."""
import csv,os,pathlib,signal,subprocess as sp,sys,tempfile,time,resource
from layout import layout
from test import PACK,NATIVE,tree,invoke,refuse,accept,NAME
R=pathlib.Path(__file__).resolve().parent
def main(out):
 rows=[]
 with tempfile.TemporaryDirectory() as td,tempfile.TemporaryDirectory() as pd:
  parent=pathlib.Path(td);(parent/'sentinel').write_bytes(b'keep');before=tree(parent);probes=pathlib.Path(pd)
  def build(label):
   p=probes/label;p.write_bytes(layout(label));p.chmod(0o755);return p
  for label in ['after-root',*[f'dir-{i}' for i in range(1,9)],'after-dirs',*[f'partial-{i}' for i in range(1,34)],*[f'file-{i}' for i in range(1,34)],'before-verifier','verifier-fail']:
   p=invoke(parent,exe=build(label));refuse(p,parent,before);rows.append(('test-only '+label,'cleanup pass'))
  p=invoke(parent,exe=build('cleanup-residue'))
  assert p.returncode==2 and not p.stdout and NAME.fullmatch(p.stderr)
  r=parent/p.stderr.strip().decode();assert set(x.name for x in r.iterdir())=={'unknown-residue'} and (r/'unknown-residue').is_file()
  assert (parent/'sentinel').read_bytes()==b'keep';import shutil;shutil.rmtree(r);assert tree(parent)==before
  rows.append(('test-only unknown cleanup residue','reported exit 2'))
  # Actual output EPIPE (reader closed). SIGPIPE blocked; no residual stage.
  rd,wr=os.pipe();os.close(rd)
  try:p=invoke(parent,stdout=wr);assert p.returncode==1 and not p.stderr and tree(parent)==before
  finally:os.close(wr)
  rows.append(('production broken acknowledgement','cleanup pass'))
  # Actual descriptor exhaustion at various process limits; failures must leave no stage.
  for lim in (10,12,14,16,18,20):
   fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
   try:
    with tempfile.TemporaryFile() as f:
     f.write(PACK);f.seek(0)
     def pre():os.dup2(fd,3,inheritable=True);resource.setrlimit(resource.RLIMIT_NOFILE,(lim,lim))
     p=sp.run([NATIVE],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,preexec_fn=pre,pass_fds=tuple({3,fd}),timeout=25)
    if p.returncode==0:
     r=accept(p,parent);shutil.rmtree(r);assert tree(parent)==before;outcome='success verified'
    else:
     refuse(p,parent,before);outcome='cleanup pass'
    rows.append((f'production RLIMIT_NOFILE {lim}',outcome))
   finally:os.close(fd)
  # Test-only deterministic stop with complete stage before independent verification,
  # then real SIGKILL. Crash must not acknowledge or publish; residue explicitly retained.
  exe=build('stop-before-verifier');fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
  try:
   with tempfile.TemporaryFile() as f:
    f.write(PACK);f.seek(0)
    p=sp.Popen([exe],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,preexec_fn=lambda:os.dup2(fd,3,inheritable=True),pass_fds=tuple({3,fd}))
    try:
     end=time.monotonic()+5
     while time.monotonic()<end:
      if 'State:\tT' in pathlib.Path(f'/proc/{p.pid}/status').read_text():break
      assert p.poll() is None;time.sleep(.002)
     else:raise AssertionError('stop not observed')
     os.kill(p.pid,signal.SIGKILL);o,e=p.communicate(timeout=5);assert (p.returncode,o,e)==(-9,b'',b'')
     residue=[x for x in parent.iterdir() if x.name.startswith('.pz-stage-')];assert len(residue)==1 and not (parent/'.pz-active').exists()
     assert (residue[0]/'profile/profile.json').is_file() and (parent/'sentinel').read_bytes()==b'keep'
     shutil.rmtree(residue[0]);assert tree(parent)==before
    finally:
     if p.poll() is None:p.kill();p.communicate()
  finally:os.close(fd)
  rows.append(('test-only stop + actual SIGKILL','no acknowledgement; private residue retained'))
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','result'));w.writerows(rows)
 print(len(rows),'fault/cleanup trials passed; test-only checkpoints explicitly separate')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
