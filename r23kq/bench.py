"""Matched full command wall time; setup/cleanup excluded."""
import csv,statistics,time
from test import *
def main(base):
 rows=[];heads={'native':NATIVE,'C-O0':base/'install-c-O0','C-O3':base/'install-c-O3'}
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td);p.chmod(0o700)
  for rep in (1,2):
   for cmd in ('stage','publish','inspect'):
    for group in range(20):
     order=list(heads);order=order[group%3:]+order[:group%3]
     if rep==2:order.reverse()
     for impl in order:
      if cmd!='stage':check(invoke(p,NATIVE,['stage'],COMP),ack('STAGED',STAGE))
      start=time.perf_counter_ns()
      r=invoke(p,heads[impl],[cmd],COMP if cmd=='stage' else b'')
      wall=(time.perf_counter_ns()-start)/1e6
      check(r,{'stage':ack('STAGED',STAGE),'publish':ack('PUBLISHED',DEST),'inspect':ack('OBSERVED_STAGE',STAGE)}[cmd])
      q=p/(DEST if cmd=='publish' else STAGE);tree(q);shutil.rmtree(q)
      rows.append((rep,cmd,group,impl,wall))
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','workload','group','implementation','wall_ms'));w.writerows(rows)
 for rep in (1,2):
  for cmd in ('stage','publish','inspect'):
   for impl in heads:
    v=[r[4] for r in rows if r[:2]==(rep,cmd) and r[3]==impl];print(rep,cmd,impl,round(statistics.median(v),3))
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
