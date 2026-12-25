"""Matched fresh-process external benchmark. Setup excluded, actual wait4 CPU."""
import csv,fcntl,os,pathlib,runpy,statistics,subprocess as sp,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'));A,stage=T['A'],T['stage']
heads={'G':[sys.executable,R.parent/'r23g/activate.py'],'KB':[R/'status-recover']}
def measure(argv,want):
 t=time.perf_counter_ns();p=sp.Popen(argv,stdout=sp.PIPE,stderr=sp.PIPE)
 pid,s,u=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(s)
 wall=(time.perf_counter_ns()-t)/1e6
 o,e=p.communicate();assert (p.returncode,o,e)==(0,want,b'')
 return wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
def memory(pid):
 vals={}
 for row in pathlib.Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
  if row.startswith(('Rss:','Pss:')):k,v,*_=row.split();vals[k.rstrip(':')]=int(v)
 return vals['Rss'],vals['Pss']
with tempfile.TemporaryDirectory() as d:
 root=pathlib.Path(d);a=stage(root).name
 ptr=root/A.STATE;pending=root/A.PENDING
 record=A.encode(dict(generation=1,current=a,previous=None))
 ptr.write_bytes(record);ptr.chmod(0o600)
 rows=[]
 for repeat in (1,2):
  for scenario,op,active,residue in [('empty-status','status',False,False),('active-status','status',True,True),('active-recover','recover',True,True),('empty-recover','recover',False,False)]:
   for pair in range(30):
    for name in (('G','KB') if pair%2==0 else ('KB','G')):
     ptr.unlink(missing_ok=True);pending.unlink(missing_ok=True)
     if active:ptr.write_bytes(record);ptr.chmod(0o600)
     if residue:pending.write_bytes(b'partial');pending.chmod(0o600)
     want=record if active else A.encode(A.EMPTY)
     wall,cpu,rss=measure([*heads[name],root,op],want)
     assert ptr.exists()==active and pending.exists()==(residue and op=='status')
     rows.append((repeat,scenario,pair,name,wall,cpu,rss))
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','scenario','pair','impl','wall_ms','cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 # Stable waiting under exclusive lock; observe direct manager only, children absent.
 fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX)
 rssrows=[]
 try:
  for i in range(10):
   ps={k:sp.Popen([*h,root,'status'],stdout=sp.PIPE,stderr=sp.PIPE) for k,h in heads.items()}
   try:
    time.sleep(.2)
    for k,p in ps.items():
     assert p.poll() is None
     rssrows.append((i,k,*memory(p.pid)))
   finally:
    for p in ps.values():p.kill();p.communicate(timeout=5)
 finally:os.close(fd)
 with (R/'run/live-memory.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('pair','impl','rss_kib','pss_kib'));w.writerows(rssrows)
 for repeat in (1,2):
  for scenario in ('empty-status','active-status','active-recover','empty-recover'):
   for impl in heads:
    v=[r for r in rows if r[0]==repeat and r[1]==scenario and r[3]==impl]
    print(repeat,scenario,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 for impl in heads:
  print('held lock memory',impl,*[statistics.median(r[i] for r in rssrows if r[1]==impl) for i in (2,3)])
 print('timed launches',len(rows),'live observations',len(rssrows))
