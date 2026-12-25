"""Matched fresh-process inspection timings; input/output identical."""
import csv,os,statistics,subprocess as sp,tempfile,time
from pathlib import Path
from test import R,build,layout,linked
from reference import inspect,wrap,MAX
from fixtures import evidence
def measure(exe,f):
 f.seek(0);start=time.perf_counter_ns();p=sp.Popen([exe],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,env={'PATH':'','LC_ALL':'C'})
 o=p.stdout.read();e=p.stderr.read();_,st,u=os.wait4(p.pid,0);wall=(time.perf_counter_ns()-start)/1e6;p.returncode=os.waitstatus_to_exitcode(st);p.stdout.close();p.stderr.close();assert (p.returncode,e)==(0,b'')
 return o,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
def main():
 rows=[]
 with tempfile.TemporaryDirectory() as td:
  heads=dict(zip(('native','C-O0','C-O3'),build(Path(td))));print('sizes',[(k,p.stat().st_size) for k,p in heads.items()])
  req=layout([(bytes(MAX-288),MAX-288,1,0)],[(0,i*8,0,0,2,0) for i in range(256)]);img=linked(req)
  cases=[('SDK-evidence',(R/'fixtures/r25b-sdk-sha256.pzi').read_bytes()),('1MiB-raw',img),('1MiB-256-evidence',wrap(img,evidence(req)))]
  for rep in (1,2):
   for label,b in cases:
    code,want=inspect(b);assert code==0
    with tempfile.TemporaryFile() as f:
     f.write(b);f.flush()
     for g in range(15):
      order=list(heads);order=order[g%3:]+order[:g%3]
      if rep==2:order.reverse()
      for impl in order:
       o,w,c,r=measure(heads[impl],f);assert o==want;rows.append((rep,label,g,impl,w,c,r))
 with (R/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(('repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for rep in (1,2):
  for label,_ in cases:
   for impl in ('native','C-O0','C-O3'):
    x=[r for r in rows if r[:2]==(rep,label) and r[3]==impl];print(rep,label,impl,*[round(statistics.median(r[i] for r in x),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main()
