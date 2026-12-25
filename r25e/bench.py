"""Matched actual workflow timing, all embedded children identical."""
import csv,statistics,subprocess as sp,tempfile,time,os
from pathlib import Path
from test import R,build,boundary
def main():
 rows=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);heads=dict(zip(('native','C-O0','C-O3'),build(t)));cwd=t/'work';cwd.mkdir()
  print('sizes',[(k,p.stat().st_size) for k,p in heads.items()],flush=True)
  req=(R/'fixtures/workflow.pzf').read_bytes();want=(R/'fixtures/updated.elf').read_bytes()
  b1,w1=boundary(65536);b2,w2=boundary()
  cases=[('catalog-sha-writer',req,want),('32-components-64KiB',b1,w1),('32-components-1MiB',b2,w2)]
  for rep in (1,2):
   for label,b,want in cases:
    with tempfile.TemporaryFile() as f:
     f.write(b);f.flush()
     for g in range(15):
      order=list(heads);order=order[g%3:]+order[:g%3]
      if rep==2:order.reverse()
      for impl in order:
       f.seek(0);start=time.perf_counter_ns();p=sp.Popen([heads[impl]],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,cwd=cwd,env={'PATH':'','LC_ALL':'C'})
       o=p.stdout.read();e=p.stderr.read();_,st,u=os.wait4(p.pid,0);wall=(time.perf_counter_ns()-start)/1e6;p.returncode=os.waitstatus_to_exitcode(st);p.stdout.close();p.stderr.close()
       assert (p.returncode,o,e)==(0,want,b'') and not list(cwd.iterdir());rows.append((rep,label,g,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
    print('finished',rep,label,flush=True)
 with (R/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(('repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for rep in (1,2):
  for label,_,_ in cases:
   for impl in heads:
    x=[r for r in rows if r[:2]==(rep,label) and r[3]==impl];print(rep,label,impl,*[round(statistics.median(r[i] for r in x),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main()
