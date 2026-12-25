"""Matched fresh processes: native and independently implemented scalar C verifiers."""
import csv,os,pathlib,statistics,subprocess as sp,sys,tempfile,time
from test import R,N,ACK,snap
from pack import build,extract_verified
def main(base):
 rows=[];heads={'native':N,'C-O0':base/'verify-c-O0','C-O3':base/'verify-c-O3'}
 with tempfile.TemporaryDirectory() as td:
  root=pathlib.Path(td);jobs={}
  for name,mut in [('healthy',None),('early-reject','LICENSE'),('late-reject','manifest.json')]:
   p=root/name;extract_verified(*build(),p)
   if mut:
    q=p/mut;b=bytearray(q.read_bytes());b[len(b)//2]^=1;q.write_bytes(b)
   jobs[name]=(p,0 if mut is None else 1)
  for rep in (1,2):
   for label,(p,expected) in jobs.items():
    before=snap(p)
    for group in range(20):
     order=list(heads);order=order[group%3:]+order[:group%3]
     if rep==2:order.reverse()
     fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
     try:
      try:os.fstat(3)
      except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
      for impl in order:
       start=time.perf_counter_ns()
       c=sp.Popen([heads[impl]],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
       b=c.stdout.read();e=c.stderr.read();_,st,u=os.wait4(c.pid,0);c.returncode=os.waitstatus_to_exitcode(st);wall=(time.perf_counter_ns()-start)/1e6
       assert (c.returncode,b,e)==(expected,ACK if expected==0 else b'',b''),(label,impl,c.returncode,b,e)
       c.stdout.close();c.stderr.close();rows.append((rep,label,group,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
     finally:
      os.close(fd)
      if dummy is not None:os.close(dummy)
    assert snap(p)==before
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for rep in (1,2):
  for label in jobs:
   for impl in heads:
    v=[r for r in rows if r[:2]==(rep,label) and r[3]==impl];print(rep,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
