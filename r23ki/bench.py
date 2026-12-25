"""Matched synchronized private stage and quarantine; fresh-process wall/CPU."""
import csv,os,pathlib,shutil,statistics,subprocess as sp,sys,tempfile,time
from test import PACK,NATIVE,WORK,NAME,QNAME,invoke,refused,inspect,tree,marker
R=pathlib.Path(__file__).resolve().parent
HEADS={'native':[NATIVE],'external':[sys.executable,R/'external.py']}
def measure(impl,src,parent,scenario):
 fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY);src.seek(0)
 try:
  op='recover' if scenario=='recover' else 'create'
  if op=='recover':refused(invoke(parent,data=b''));snap=tree(parent/WORK)
  start=time.perf_counter_ns();p=sp.Popen([*HEADS[impl],op],stdin=src,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
  _,status,u=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status);wall=(time.perf_counter_ns()-start)/1e6;o,e=p.communicate()
  if scenario=='healthy':
   assert p.returncode==0 and not e and NAME.fullmatch(o);r=parent/o.strip().decode();inspect(r);shutil.rmtree(r)
  elif scenario=='recover':
   assert p.returncode==0 and not e and QNAME.fullmatch(o);r=parent/o.strip().decode();assert tree(r)==snap;shutil.rmtree(r)
  else:
   assert (p.returncode,o,e)==(1,b'',b'');marker(parent);q=invoke(parent,'recover',b'');assert q.returncode==0 and QNAME.fullmatch(q.stdout);shutil.rmtree(parent/q.stdout.strip().decode())
  assert not list(parent.iterdir())
  return wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
 finally:os.close(fd)
def memory(pid):
 vals={}
 for line in pathlib.Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
  if line.startswith(('Rss:','Pss:')):k,v,*_=line.split();vals[k.rstrip(':')]=int(v)
 return vals['Rss'],vals['Pss']
def main():
 rows=[];mem=[];bad=PACK[:192]+bytes([PACK[192]^1])+PACK[193:]
 with tempfile.TemporaryDirectory() as d:
  parent=pathlib.Path(d)
  for repeat in (1,2):
   for label,b in [('healthy',PACK),('bad-signature',bad),('recover',b'')]:
    with tempfile.TemporaryFile() as f:
     f.write(b);f.flush()
     for pair in range(20):
      for impl in list(HEADS)[::1 if pair%2==0 else -1]:rows.append((repeat,label,pair,impl,*measure(impl,f,parent,label)))
  for i in range(10):
   for impl,head in HEADS.items():
    fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
    try:
     p=sp.Popen([*head,'create'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
     try:time.sleep(.2);assert p.poll() is None;mem.append((i,impl,*memory(p.pid)))
     finally:p.stdin.close();p.stdin=None;p.communicate(timeout=35)
    finally:os.close(fd)
    q=invoke(parent,'recover',b'');assert q.returncode==0 and QNAME.fullmatch(q.stdout);shutil.rmtree(parent/q.stdout.strip().decode())
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','case','pair','impl','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 with (R/'run/live-memory.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('group','impl','parent_rss_kib','parent_pss_kib'));w.writerows(mem)
 for repeat in (1,2):
  for label in ('healthy','bad-signature','recover'):
   for impl in HEADS:
    v=[r for r in rows if r[:2]==(repeat,label) and r[3]==impl];print(repeat,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 for impl in HEADS:print('blocked parent RSS/PSS',impl,*[statistics.median(r[i] for r in mem if r[1]==impl) for i in (2,3)])
 print('timed launches',len(rows),'live observations',len(mem))
if __name__=='__main__':main()
