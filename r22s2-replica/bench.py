"""Matched equal-role S1/S2 native handoff; external timing and /proc observations."""
import pathlib,os,tempfile,time,resource,csv,statistics,signal,sys,platform,subprocess as sp
import regression as x
import test as policy
R=pathlib.Path(__file__).resolve().parent
import importlib.util
spec=importlib.util.spec_from_file_location('s1_test',R.parent/'r22s1/test.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
v=x.v
def start(variant,e,fd):
 return old.start(e,fd) if variant=='S1' else policy.start(e,fd,0,os.getuid(),os.getuid())
def total():
 r=resource.getrusage(resource.RUSAGE_CHILDREN);return (r.ru_utime+r.ru_stime)*1000
def csvout(name,header,rows):
 with (R/'run'/name).open('w') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(rows)
def memory(pid):
 d={}
 try:
  for line in pathlib.Path(f'/proc/{pid}/status').read_text().splitlines():
   k,_,val=line.partition(':')
   if k in ('VmSize','VmRSS','VmHWM','RssAnon','RssFile','RssShmem'):d[k]=int(val.split()[0])
 except (OSError,ValueError):pass
 return [d.get(k,'') for k in ('VmSize','VmRSS','VmHWM','RssAnon','RssFile','RssShmem')]
rows=[];batches=[];startup=[];mem=[]
with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
 t=pathlib.Path(tmp)
 for rep,order in ((1,('S1','S2')),(2,('S2','S1'))):
  for variant in order:
   d,fd=x.root(t,f'{rep}-{variant}')
   e=x.Handoff();cpu=total();start_batch=time.perf_counter_ns();p=start(variant,e,fd)
   try:
    for i in range(1,46):
     rec=v.transition(i,0xffffffff if i==1 else i%2,0 if i==1 else 1-i%2)
     ticket=v.advance(0,rec)
     for op in ('a','q'):
      start_ns=time.perf_counter_ns()
      x.transact(e,op=op,ticket=ticket if op=='a' else b'',record=rec)
      rows.append((rep,i,op,variant,(time.perf_counter_ns()-start_ns)/1e6))
      assert (d/'active.pkg').read_bytes()==ticket
   finally:x.finish(p);e.close();os.close(fd)
   batches.append((rep,variant,90,(time.perf_counter_ns()-start_batch)/1e6,total()-cpu))
  for i in range(15):
   for variant in order if i%2==0 else order[::-1]:
    d,fd=x.root(t,f'start-{rep}-{i}-{variant}');e=x.Handoff();begin=time.perf_counter_ns();p=start(variant,e,fd)
    try:
     x.transact(e,code=2)
     startup.append((rep,i,variant,(time.perf_counter_ns()-begin)/1e6))
     if i<5:
      x.idle(p);mem.append((rep,i,variant,'idle-parent',*memory(p.pid)))
      with e.connect() as peer:
       peer.sendall(b'x');worker=x.wait_child(p)
       # Sample live worker after exact partial request is blocked.
       mem.append((rep,i,variant,'blocked-worker',*memory(worker)))
       mem.append((rep,i,variant,'active-parent',*memory(p.pid)))
       os.kill(worker,signal.SIGKILL);assert x.recv(peer)==b''
      x.idle(p);x.transact(e,code=2)
    finally:x.finish(p);e.close();os.close(fd)
csvout('transactions.csv',['repeat','sequence','operation','variant','wall_ms'],rows)
csvout('batch.csv',['repeat','variant','operations','batch_wall_ms','reaped_child_cpu_ms'],batches)
csvout('startup.csv',['repeat','trial','variant','spawn_to_first_authenticated_query_ms'],startup)
csvout('memory.csv',['repeat','trial','variant','process_scope','VmSize_kib','VmRSS_kib','VmHWM_kib','RssAnon_kib','RssFile_kib','RssShmem_kib'],mem)
summ=[]
for rep in (1,2):
 for op in ('a','q','startup'):
  vals=[]
  for variant in ('S1','S2'):
   a=[r[4] for r in rows if (r[0],r[2],r[3])==(rep,op,variant)] if op!='startup' else [r[3] for r in startup if (r[0],r[2])==(rep,variant)]
   vals.append(statistics.median(a))
  summ.append((rep,op,*vals))
csvout('summary.csv',['repeat','operation','S1_median_ms','S2_median_ms'],summ)
print('PASS',len(rows)//2,'matched steady workload pairs;',len(startup)//2,'matched startup pairs;',len(mem),'live memory status observations')
