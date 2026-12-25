"""Independent matched fresh process timings: direct native child vs native/C facades."""
import csv,os,pathlib,statistics,subprocess as sp,sys,tempfile,time
from test import R,N,ROOT,PINS,make_stage,make_journal,write_state,target,snap,direct
def main(base):
 rows=[]
 with tempfile.TemporaryDirectory() as d:
  root=pathlib.Path(d);jobs={}
  for label,args in [('empty-status',('status',)),('empty-inventory',('inventory',)),('mixed-inventory',('inventory',))]:
   p=root/label;p.mkdir(mode=0o700)
   if label=='mixed-inventory':
    stages=[make_stage(p,i+1) for i in range(12)];write_state(p,12,stages[-1].name,stages[-2].name)
    for i,s in enumerate(stages[:-2]):make_journal(p,3,i+1,i,s.name)
    for i in range(6):
     q=make_stage(p,100+i);q.rename(p/target(q.name,12))
   ref=direct(p,args);assert ref.returncode==0 and not ref.stderr
   exe=[ROOT/PINS['kd'][0],p,'status'] if args[0]=='status' else [ROOT/PINS['km'][0]]
   jobs[label]=(p,args,ref.stdout,exe)
  for repeat in (1,2):
   for label,(p,args,expected,exe) in jobs.items():
    before=snap(p)
    heads={'direct':exe,'native':[N,*args],'C-O0':[base/'sdk-c-O0',*args],'C-O3':[base/'sdk-c-O3',*args]}
    for group in range(20):
     order=list(heads);order=order[group%4:]+order[:group%4]
     if repeat==2:order.reverse()
     fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
     try:
      try:os.fstat(3)
      except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
      for impl in order:
       start=time.perf_counter_ns()
       c=sp.Popen(heads[impl],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
       b=c.stdout.read();e=c.stderr.read();_,st,u=os.wait4(c.pid,0);c.returncode=os.waitstatus_to_exitcode(st);wall=(time.perf_counter_ns()-start)/1e6
       assert (c.returncode,b,e)==(0,expected,b''),(label,impl,c.returncode,b,e)
       c.stdout.close();c.stderr.close();rows.append((repeat,label,group,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
     finally:
      os.close(fd)
      if dummy is not None:os.close(dummy)
    assert snap(p)==before
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for repeat in (1,2):
  for label in jobs:
   for impl in ('direct','native','C-O0','C-O3'):
    v=[r for r in rows if r[:2]==(repeat,label) and r[3]==impl];print(repeat,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
