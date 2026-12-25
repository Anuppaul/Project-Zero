"""Matched destructive-workload timing; restore disposable fixture outside timer."""
import csv,os,pathlib,statistics,subprocess as sp,sys,tempfile,time
from test import R,N,make_stage,make_journal,write_state,snap,target,ack,moved,original
def main(base):
 heads={'native':N,'C-O0':base/'restore-c-O0','C-O3':base/'restore-c-O3'};rows=[]
 with tempfile.TemporaryDirectory() as d:
  root=pathlib.Path(d);parents={}
  for label,count,gen in [('one',1,0),('three',3,2),('twelve',12,10)]:
   p=root/label;p.mkdir(mode=0o700);stages=[make_stage(p,i+1) for i in range(count)]
   name=target(stages[0].name,0);stages[0].rename(p/name);parents[label]=(p,name,gen)
   if gen:
    write_state(p,gen,stages[-1].name,stages[-2].name)
    for i,s in enumerate(stages[1:]):make_journal(p,3,i+1,min(i,gen-1),s.name)
   if count==12:
    q=make_stage(p,99);q.rename(p/target(q.name,gen-1))
  for repeat in (1,2):
   for label,(p,name,gen) in parents.items():
    before=snap(p)
    for group in range(20):
     order=list(heads);order=order[group%3:]+order[:group%3]
     if repeat==2:order.reverse()
     fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
     try:
      try:os.fstat(3)
      except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
      for impl in order:
       start=time.perf_counter_ns()
       c=sp.Popen([heads[impl],str(gen),name],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
       b=c.stdout.read();e=c.stderr.read();_,st,u=os.wait4(c.pid,0);c.returncode=os.waitstatus_to_exitcode(st);wall=(time.perf_counter_ns()-start)/1e6
       assert (c.returncode,b,e)==(0,ack(name),b''),(label,impl,c.returncode,b,e)
       c.stdout.close();c.stderr.close()
       rows.append((repeat,label,group,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
       moved(p,before,name)
       # Test harness only: reset same stage inode/namespace, never production rollback.
       (p/original(name)).rename(p/name);assert snap(p)==before
     finally:
      os.close(fd)
      if dummy is not None:os.close(dummy)
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for repeat in (1,2):
  for label in parents:
   for impl in heads:
    v=[r for r in rows if r[:2]==(repeat,label) and r[3]==impl];print(repeat,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
