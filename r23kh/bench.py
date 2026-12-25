"""Fresh-process matched stage creation vs unchanged external R23-F."""
import csv,os,pathlib,shutil,statistics,subprocess as sp,sys,tempfile,time
from test import PACK,NATIVE,ROOT,NAME,inspect
R=pathlib.Path(__file__).resolve().parent
HEADS={'native':[NATIVE],'external':[sys.executable,ROOT/'r23f/stage.py']}
def measure(impl,src,parent,valid):
 fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY);src.seek(0)
 try:
  cmd=HEADS[impl]+([parent] if impl=='external' else [])
  start=time.perf_counter_ns()
  if impl=='native':p=sp.Popen(cmd,stdin=src,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
  else:p=sp.Popen(cmd,stdin=src,stdout=sp.PIPE,stderr=sp.PIPE)
  _,status,u=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
  wall=(time.perf_counter_ns()-start)/1e6;o,e=p.communicate()
  if valid:
   assert p.returncode==0 and not e
   root=(parent/o.strip().decode()) if impl=='native' else pathlib.Path(o.strip().decode())
   assert root.parent==parent and NAME.fullmatch((root.name+'\n').encode());inspect(root);shutil.rmtree(root)
  else:assert p.returncode==1 and not o
  assert not list(parent.iterdir())
  return wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
 finally:os.close(fd)
def memory(pid):
 vals={}
 for l in pathlib.Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
  if l.startswith(('Rss:','Pss:')):k,v,*_=l.split();vals[k.rstrip(':')]=int(v)
 return vals['Rss'],vals['Pss']
def main():
 rows=[];mem=[]
 with tempfile.TemporaryDirectory() as d:
  parent=pathlib.Path(d);bad=PACK[:192]+bytes([PACK[192]^1])+PACK[193:]
  for repeat in (1,2):
   for label,b,valid in [('healthy',PACK,True),('bad-signature',bad,False)]:
    with tempfile.TemporaryFile() as f:
     f.write(b);f.flush()
     for pair in range(20):
      for impl in list(HEADS)[::1 if pair%2==0 else -1]:rows.append((repeat,label,pair,impl,*measure(impl,f,parent,valid)))
  # Parent process only, settled while native admission child is waiting on open stdin.
  for i in range(10):
   for impl in HEADS:
    fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
    cmd=HEADS[impl]+([parent] if impl=='external' else [])
    try:
     if impl=='native':p=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
     else:p=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
     try:
      time.sleep(.15);assert p.poll() is None;mem.append((i,impl,*memory(p.pid)))
     finally:p.stdin.close();p.stdin=None;p.communicate(timeout=25)
    finally:os.close(fd)
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','scenario','pair','impl','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 with (R/'run/live-memory.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('group','impl','parent_rss_kib','parent_pss_kib'));w.writerows(mem)
 for repeat in (1,2):
  for label in ('healthy','bad-signature'):
   for impl in HEADS:
    v=[r for r in rows if r[:2]==(repeat,label) and r[3]==impl]
    print(repeat,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 for impl in HEADS:print('blocked parent memory',impl,*[statistics.median(r[i] for r in mem if r[1]==impl) for i in (2,3)])
 print('timed launches',len(rows),'live observations',len(mem))
if __name__=='__main__':main()
