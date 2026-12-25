"""External direct comparison with all three independent native binaries."""
import csv,pathlib,random,runpy,subprocess as sp,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'));A,stage,rec,image=(T[k] for k in ('A','stage','rec','image'))
FROZEN={'activate':R.parent/'r23ka/activate-native','status':R.parent/'r23kb/status-recover','recover':R.parent/'r23kb/status-recover','rollback':R.parent/'r23kc/rollback-native'}
KD=R/'lifecycle-native'
def main(out):
 rows=[]
 def ok(label,cond,detail=''):
  assert cond,(label,detail);rows.append((label,'pass'))
 def run(exe,root,*args,inp=b''):return sp.run([exe,root,*map(str,args)],input=inp,capture_output=True,timeout=15)
 def state(g,c,p=None):return A.encode(dict(generation=g,current=c,previous=p))
 with tempfile.TemporaryDirectory() as d:
  t=pathlib.Path(d);root=t/'root';root.mkdir(mode=0o700);data=t/'data';data.mkdir(mode=0o700)
  a,b,c=[stage(root).name for _ in range(3)];ptr=root/A.STATE;pending=root/A.PENDING
  def put(v,residue):
   ptr.unlink(missing_ok=True);pending.unlink(missing_ok=True)
   if v is not None:ptr.write_bytes(v);ptr.chmod(0o600)
   if residue:pending.write_bytes(b'partial');pending.chmod(0o600)
  def snap():return (ptr.read_bytes() if ptr.exists() else None,pending.read_bytes() if pending.exists() else None)
  def compare(before,residue,op,*args):
   results=[]
   for exe in (FROZEN[op],KD):
    put(before,residue);p=run(exe,root,op,*args);results.append((p.returncode,p.stdout,snap()))
    ok('valid exit and no success diagnostic',p.returncode in (0,1) and (p.returncode!=0 or not p.stderr))
   ok('exact native parity',results[0]==results[1],(op,args,before,results))
   return results[-1]
  rng=random.Random(2304)
  for i in range(400):
   g=rng.choice([1,2,3,9,99,2**63-2,2**63-1]);cur=rng.choice([a,b,c]);prev=rng.choice([None,*[n for n in (a,b,c) if n!=cur]]) if g>=2 else None
   before=rng.choice([None,state(g,cur,prev),state(g,cur,prev),b'{}',state(g,cur,prev)+b'\n'])
   op=rng.choice(list(FROZEN));args=[];residue=bool(rng.randrange(2))
   if op in ('activate','rollback'):args.append(rng.choice([0,1,g,max(0,g-1),g+1,'02','+2']))
   if op=='activate':args.append(rng.choice([a,b,c,'.pz-stage-'+'0'*32,'../x','']))
   compare(before,residue,op,*args)
  # All four operations exercised in one lifecycle, including reused J-C journal
  # while the current stage is corrupted; recovery must never promote pending.
  put(None,True)
  def ack(op,want,*args):
   p=run(KD,root,op,*args);ok('exact consolidated acknowledgement',(p.returncode,p.stdout,p.stderr)==(0,want,b''),(op,p.returncode,p.stdout,p.stderr))
  jc=R.parent/'r23jc-abs/launch-active'
  def launch(g,name,op,inp=b'',want=b''):
   p=run(jc,root,g,name,'store-'+op,data,inp=inp);ok('unchanged J-C consumer',(p.returncode,p.stdout,p.stderr)==(0,want,b''),(p.returncode,p.stderr))
  records=[]
  for g,name,prior in ((0,a,None),(1,b,a)):
   want=state(g+1,name,prior);ack('activate',want,g,name);ack('status',want)
   records.append(rec(g+1,{1:('record'+str(g+1)).encode()}));launch(g+1,name,'commit',records[-1]);launch(g+1,name,'snapshot',want=image(records))
  f=root/b/'profile/lib/network-sdk-v1.0.bin';x=f.read_bytes();f.write_bytes(bytes([x[0]^1])+x[1:])
  ok('corrupt active refuses status',run(KD,root,'status').returncode==1)
  pending.write_bytes(b'torn');pending.chmod(0o600)
  ok('corrupt active refuses recovery',run(KD,root,'recover').returncode==1 and pending.exists())
  ack('rollback',state(3,a),2);ack('status',state(3,a));ack('recover',state(3,a));launch(3,a,'check');launch(3,a,'snapshot',want=image(records))
  ok('application data unchanged',(data/'versions.pzt').read_bytes()==image(records))
  ok('rollback cannot toggle',run(KD,root,'rollback',3).returncode==1)
  ack('activate',state(4,c,a),3,c);ack('rollback',state(5,a),4)
  launch(5,a,'snapshot',want=image(records))
  for args in ((),('status','2'),('recover','2'),('activate',),('activate','2'),('rollback',),('rollback','2','extra'),('unknown',),('statusx',),('',)):
   before=snap();p=run(KD,root,*args);ok('strict dispatch preserves state',p.returncode==1 and not p.stdout and snap()==before)
 with open(out,'w',newline='') as f:
  w=csv.writer(f);w.writerow(('assertion','detail'));w.writerows(rows)
 print(len(rows),'direct native parity/consumer assertions passed')
if __name__=='__main__':main(sys.argv[1])
