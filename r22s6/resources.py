"""External procfs resident memory observation, matched S5/S6 handoff."""
import csv,os,pathlib,signal,tempfile,statistics,subprocess as sp
import test as x
R=pathlib.Path(__file__).resolve().parent
rows=[]
def memory(pid):
 status=pathlib.Path(f'/proc/{pid}/status').read_text().splitlines()
 return [int(next(l.split()[1] for l in status if l.startswith(k+':'))) for k in ('VmRSS','VmSize')]
with tempfile.TemporaryDirectory() as tmp:
 for i in range(10):
  for variant in (('S5','S6') if i%2==0 else ('S6','S5')):
   d,fd=x.root(pathlib.Path(tmp),f'{i}-{variant}');path=x.Handoff()
   if variant=='S6':p=x.start(path,fd)
   else:
    p=sp.Popen([R.parent/'r22s5/authority-handoff',str(path.fileno()),str(fd),'a',str(os.getuid()),str(os.getuid()),str(os.getpid()),str(os.geteuid()),str(os.getegid())],pass_fds=(path.fileno(),fd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
    p.stdin.write(x.v.SERVER_SK);p.stdin.close()
   try:
    x.transact(path,code=2);x.idle(p)
    rows.append((i,variant,'idle-parent',*memory(p.pid)))
    with path.connect() as s:
     s.sendall(b'x');k=x.stop_child(p)
     rows.append((i,variant,'stopped-worker',*memory(k)))
     os.kill(k,signal.SIGKILL);x.ck(x.recv(s)==b'','worker closed')
    x.idle(p)
   finally:x.finish(p);path.close();os.close(fd)
with (R/'run/memory.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','variant','state','VmRSS_KiB','VmSize_KiB']);w.writerows(rows)
for state in ('idle-parent','stopped-worker'):
 for v in ('S5','S6'):
  q=[r for r in rows if r[1:3]==(v,state)]
  print(state,v,'median RSS KiB',statistics.median(r[3] for r in q),'median VmSize KiB',statistics.median(r[4] for r in q))
print('PASS',len(rows),'memory observations')
