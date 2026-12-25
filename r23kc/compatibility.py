"""Independent end-to-end native activation, rollback, status/recovery and consumer."""
import pathlib,runpy,subprocess as sp,tempfile
R=pathlib.Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'));A,stage,rec,image=(T[k] for k in ('A','stage','rec','image'))
n=0
def ok(cond):
 global n
 assert cond;n+=1
def run(argv,inp=b''):return sp.run(argv,input=inp,capture_output=True,timeout=15)
def ack(p,want):ok((p.returncode,p.stdout,p.stderr)==(0,want,b''))
with tempfile.TemporaryDirectory() as d:
 t=pathlib.Path(d);root=t/'root';root.mkdir(mode=0o700);data=t/'data';data.mkdir(mode=0o700)
 a,b,c=[stage(root).name for _ in range(3)]
 KA=R.parent/'r23ka/activate-native';KB=R.parent/'r23kb/status-recover';JC=R.parent/'r23jc-abs/launch-active';KC=R/'rollback-native'
 def state(g,c,p=None):return A.encode(dict(generation=g,current=c,previous=p))
 def launch(g,name,op,inp=b'',want=b''):ack(run([JC,root,str(g),name,'store-'+op,data],inp),want)
 records=[]
 for g,name,prior in ((0,a,None),(1,b,a)):
  want=state(g+1,name,prior);ack(run([KA,root,'activate',str(g),name]),want);ack(run([KB,root,'status']),want)
  records.append(rec(g+1,{1:('record'+str(g+1)).encode()}));launch(g+1,name,'commit',records[-1]);launch(g+1,name,'snapshot',want=image(records))
  ok((data/'versions.pzt').read_bytes()==image(records))
 # Current profile corrupt: status and launch refuse, previously verified stage remains good.
 f=root/b/'profile/lib/network-sdk-v1.0.bin';x=f.read_bytes();f.write_bytes(bytes([x[0]^1])+x[1:])
 ok(run([KB,root,'status']).returncode==1)
 ok(run([JC,root,'2',b,'store-check',data]).returncode==125)
 pending=root/A.PENDING;pending.write_bytes(b'torn');pending.chmod(0o600)
 want=state(3,a);ack(run([KC,root,'rollback','2']),want);ok(not pending.exists())
 ack(run([KB,root,'status']),want);ack(run([KB,root,'recover']),want);launch(3,a,'check');launch(3,a,'snapshot',want=image(records))
 ok((data/'versions.pzt').read_bytes()==image(records))
 ok(run([JC,root,'2',b,'store-check',data]).returncode==125)
 ok(run([KC,root,'rollback','2']).returncode==1);ok(run([KC,root,'rollback','3']).returncode==1)
 # Re-activate another clean stage then rollback again, preserving application data.
 ack(run([KA,root,'activate','3',c]),state(4,c,a))
 records.append(rec(3,{1:b'third record'}));launch(4,c,'commit',records[-1]);launch(4,c,'snapshot',want=image(records))
 ack(run([KC,root,'rollback','4']),state(5,a));ack(run([KB,root,'recover']),state(5,a))
 launch(5,a,'check');launch(5,a,'snapshot',want=image(records))
 ok((data/'versions.pzt').read_bytes()==image(records))
 print(n,'independent native compatibility assertions passed')
