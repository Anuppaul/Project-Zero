"""Matched native-v-native wall/CPU and held-lock manager memory."""
import csv,fcntl,os,pathlib,runpy,statistics,subprocess as sp,tempfile,time
R=pathlib.Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'));A,stage=T['A'],T['stage']
F={'activate':R.parent/'r23ka/activate-native','status':R.parent/'r23kb/status-recover','recover':R.parent/'r23kb/status-recover','rollback':R.parent/'r23kc/rollback-native'}
KD=R/'lifecycle-native'
def measure(argv,want):
 t=time.perf_counter_ns();p=sp.Popen(argv,stdout=sp.PIPE,stderr=sp.PIPE)
 pid,s,u=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(s)
 wall=(time.perf_counter_ns()-t)/1e6;o,e=p.communicate();assert (p.returncode,o,e)==(0,want,b'')
 return wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
def memory(pid):
 vals={}
 for row in pathlib.Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
  if row.startswith(('Rss:','Pss:')):k,v,*_=row.split();vals[k.rstrip(':')]=int(v)
 return vals['Rss'],vals['Pss']
with tempfile.TemporaryDirectory() as d:
 root=pathlib.Path(d);a,b=[stage(root).name for _ in range(2)];ptr=root/A.STATE;pending=root/A.PENDING
 def state(g,c,p=None):return A.encode(dict(generation=g,current=c,previous=p))
 scenarios=[('first','activate',['0',a],None,False,state(1,a)),('replacement','activate',['1',b],state(1,a),False,state(2,b,a)),('empty-status','status',[],None,False,A.encode(A.EMPTY)),('active-status','status',[],state(2,b,a),True,state(2,b,a)),('active-recover','recover',[],state(2,b,a),True,state(2,b,a)),('rollback','rollback',['2'],state(2,b,a),False,state(3,a))]
 rows=[]
 for repeat in (1,2):
  for case,op,args,before,residue,want in scenarios:
   for pair in range(30):
    for impl in (('frozen','KD') if pair%2==0 else ('KD','frozen')):
     ptr.unlink(missing_ok=True);pending.unlink(missing_ok=True)
     if before is not None:ptr.write_bytes(before);ptr.chmod(0o600)
     if residue:pending.write_bytes(b'partial');pending.chmod(0o600)
     wall,cpu,rss=measure([F[op] if impl=='frozen' else KD,root,op,*args],want)
     assert (ptr.read_bytes() if ptr.exists() else None)==(before if op in ('status','recover') else want)
     assert pending.exists()==(residue and op=='status')
     rows.append((repeat,case,pair,impl,wall,cpu,rss))
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','scenario','pair','impl','wall_ms','cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX);rssrows=[]
 try:
  for case,op,args,before,residue,want in scenarios:
   if case not in ('replacement','active-status','active-recover','rollback'):continue
   for i in range(5):
    ps={'frozen':sp.Popen([F[op],root,op,*args],stdout=sp.PIPE,stderr=sp.PIPE),'KD':sp.Popen([KD,root,op,*args],stdout=sp.PIPE,stderr=sp.PIPE)}
    try:
     time.sleep(.15)
     for k,p in ps.items():
      assert p.poll() is None;rssrows.append((case,i,k,*memory(p.pid)))
    finally:
     for p in ps.values():p.kill();p.communicate(timeout=5)
 finally:os.close(fd)
 with (R/'run/live-memory.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('scenario','pair','impl','rss_kib','pss_kib'));w.writerows(rssrows)
 for repeat in (1,2):
  for case,*_ in scenarios:
   for impl in ('frozen','KD'):
    v=[r for r in rows if r[0]==repeat and r[1]==case and r[3]==impl]
    print(repeat,case,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 for impl in ('frozen','KD'):print('held lock memory',impl,*[statistics.median(r[i] for r in rssrows if r[2]==impl) for i in (3,4)])
 print('timed launches',len(rows),'live observations',len(rssrows))
