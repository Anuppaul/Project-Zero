"""Matched full workflows, direct native and equivalent native/C dispatchers."""
import statistics
from test import *
def main(base):
 rows=[]
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td);p.chmod(0o700)
  for rep in (1,2):
   for cmd in ('stage','inspect','inventory'):
    heads={'direct':ROOT/PINS[DISPATCH[cmd]][0],'native':NATIVE,'C-O0':base/'deploy-c-O0','C-O3':base/'deploy-c-O3'}
    for group in range(20):
     order=list(heads);order=order[group%4:]+order[:group%4]
     if rep==2:order.reverse()
     for impl in order:
      if cmd!='stage':check(call_direct(p,'stage',COMP),('STAGED '+STAGE+'\n').encode())
      if cmd=='inventory':(p/SLOTS[0]).mkdir(mode=0o700)
      before=snap(p);data=COMP if cmd=='stage' else b''
      want=('STAGED '+STAGE+'\n').encode() if cmd=='stage' else call_direct(p,cmd).stdout
      start=time.perf_counter_ns();r=run(p,heads[impl],[cmd],data);ms=(time.perf_counter_ns()-start)/1e6;check(r,want)
      if cmd!='stage':assert snap(p)==before
      else:check(call_direct(p,'inspect'),('OBSERVED_STAGE '+STAGE+'\n').encode())
      for q in p.iterdir():shutil.rmtree(q)
      rows.append((rep,cmd,group,impl,ms))
 with (R/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(['repeat','workload','group','implementation','wall_ms']);w.writerows(rows)
 for rep in (1,2):
  for cmd in ('stage','inspect','inventory'):
   for impl in heads:print(rep,cmd,impl,round(statistics.median(r[4] for r in rows if r[:2]==(rep,cmd) and r[3]==impl),3))
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
