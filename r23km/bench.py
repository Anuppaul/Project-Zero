"""Matched fresh process three-way benchmark. C binaries comparison only."""
import csv,os,pathlib,statistics,subprocess as sp,sys,tempfile,time
from test import R,N,KJ,make_stage,make_journal,write_state,invoke,target
from decode import decode
def main(base):
 heads={'native':N,'C-O0':base/'inventory-c-O0','C-O3':base/'inventory-c-O3'}
 rows=[]
 with tempfile.TemporaryDirectory() as d:
  root=pathlib.Path(d);parents={}
  for label,count in [('empty',0),('two',2),('twelve',12)]:
   p=root/label;p.mkdir(mode=0o700);parents[label]=p
   stages=[make_stage(p,i+1) for i in range(count)]
   if count:
    write_state(p,count,stages[-1].name,stages[-2].name)
    for i,s in enumerate(stages[:-2] if count>2 else stages):make_journal(p,3,i+1,i,s.name)
   if count:
    for i in range(1 if count==2 else 6):
     q=make_stage(p,100+i);q.rename(p/target(q.name,count))
   if count==12:
    make_journal(p,4,40,12,None);(p/'.pz-ki-work').mkdir(mode=0o700)
  for repeat in (1,2):
   for label,p in parents.items():
    expected=invoke(p).stdout;assert decode(expected)['state']==(0 if label=='empty' else 1)
    for group in range(20):
     order=list(heads);order=order[group%3:]+order[:group%3]
     if repeat==2:order.reverse()
     fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
     try:
      try:os.fstat(3)
      except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
      for impl in order:
       start=time.perf_counter_ns()
       c=sp.Popen([heads[impl]],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
       # Drain stdout before wait4, even for large report pipes.
       b=c.stdout.read();e=c.stderr.read();_,st,u=os.wait4(c.pid,0);c.returncode=os.waitstatus_to_exitcode(st);wall=(time.perf_counter_ns()-start)/1e6
       assert (c.returncode,b,e)==(0,expected,b''),(label,impl,c.returncode)
       c.stdout.close();c.stderr.close()
       rows.append((repeat,label,group,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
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
