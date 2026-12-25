"""Independent unchanged native consumer and strict CLI checks."""
import pathlib,runpy,subprocess as sp,tempfile,sys
R=pathlib.Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'));A,stage,rec,image=(T[k] for k in ('A','stage','rec','image'))
n=0
def ok(cond):
 global n
 assert cond;n+=1
with tempfile.TemporaryDirectory() as d:
 t=pathlib.Path(d);root=t/'root';root.mkdir(mode=0o700);data=t/'data';data.mkdir(mode=0o700)
 a,b=[stage(root).name for _ in range(2)]
 def run(argv,inp=b''):return sp.run(argv,input=inp,capture_output=True,timeout=15)
 def ack(p,want):ok((p.returncode,p.stdout,p.stderr)==(0,want,b''))
 def read(op,want):ack(run([R/'status-recover',root,op]),want)
 def launch(g,stage,op,inp=b'',want=b''):ack(run([R.parent/'r23jc-abs/launch-active',root,str(g),stage,'store-'+op,data],inp),want)
 records=[]
 for g,name,prior in ((0,a,None),(1,b,a)):
  state=A.encode(dict(generation=g+1,current=name,previous=prior))
  ack(run([R.parent/'r23ka/activate-native',root,'activate',str(g),name]),state)
  pending=root/A.PENDING;pending.write_bytes(b'torn');pending.chmod(0o600)
  read('status',state);ok(pending.exists())
  read('recover',state);ok(not pending.exists())
  records.append(rec(g+1,{1:('record'+str(g+1)).encode()}))
  launch(g+1,name,'commit',records[-1]);launch(g+1,name,'snapshot',want=image(records))
  ok((data/'versions.pzt').read_bytes()==image(records))
 ack(run([sys.executable,R.parent/'r23g/activate.py',root,'rollback','2']),A.encode(dict(generation=3,current=a,previous=None)))
 want=A.encode(dict(generation=3,current=a,previous=None));read('status',want);read('recover',want)
 launch(3,a,'check');launch(3,a,'snapshot',want=image(records))
 for args in ([],[root],[root,'statusx'],[root,'recoverx'],[root,'rollback'],[root,'status','extra'],[root,'activate'],[root,'']):
  p=run([R/'status-recover',*args]);ok(p.returncode==1 and not p.stdout and (root/A.STATE).read_bytes()==want)
 print(n,'independent compatibility assertions passed')
