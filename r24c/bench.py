"""Fair same-SDK matched fresh-process lifecycle timings; setup excluded."""
import csv,os,statistics,subprocess as sp,tempfile,time
from pathlib import Path
from sdk import ROOT,extract
from test import record,snapshot
def measure(args):
 start=time.perf_counter_ns();p=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,env={'PATH':'','LC_ALL':'C'})
 o=p.stdout.read();e=p.stderr.read();_,st,u=os.wait4(p.pid,0);wall=(time.perf_counter_ns()-start)/1e6;p.returncode=os.waitstatus_to_exitcode(st);p.stdout.close();p.stderr.close();assert (p.returncode,e)==(0,b'')
 return o,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
def main():
 rows=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);sdk=extract(t/'sdk');store=t/'store';store.mkdir();path=store/'versions.pzt'
  initial=snapshot([record(i,1,str(i).encode()) for i in range(1,65)])
  for v in (1,2):
   heads={'native':ROOT/f'app/notevault-v{v}'}
   for opt in ('O0','O3'):
    exe=t/f'v{v}-C-{opt}';sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-s','-'+opt,f'-DV2={v-1}',ROOT/'app/notevault.c','-o',exe],check=True);heads['C-'+opt]=exe
   print('size',v,*[(k,p.stat().st_size) for k,p in heads.items()])
   for rep in (1,2):
    for label,args,want in [('latest',('get','latest','1'),b'64'),('historical',('get','1','1'),b'1'),('commit',('put','65','1','updated'),b'')]:
     expected=initial[:8]+(65).to_bytes(8,'little')+initial[16:]+record(65,1,b'updated')
     for group in range(10):
      order=list(heads);order=order[group%3:]+order[:group%3]
      if rep==2:order.reverse()
      for impl in order:
       path.write_bytes(initial);path.chmod(0o600)
       with path.open('rb') as f:os.fsync(f.fileno())
       o,w,c,r=measure([heads[impl],sdk,store,*args]);assert o==want
       assert path.read_bytes()==(expected if label=='commit' else initial)
       rows.append((v,rep,label,group,impl,w,c,r))
 with (ROOT/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(('version','repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for v in (1,2):
  for rep in (1,2):
   for label in ('latest','historical','commit'):
    for impl in ('native','C-O0','C-O3'):
     x=[r for r in rows if r[:3]==(v,rep,label) and r[4]==impl];print(v,rep,label,impl,*[round(statistics.median(r[i] for r in x),3) for i in (5,6,7)])
 print('timed launches',len(rows))
if __name__=='__main__':main()
