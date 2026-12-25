"""External integration with existing native lifecycle and consumer; concurrent stage creation."""
import csv,json,os,pathlib,runpy,subprocess as sp,sys,tempfile
from test import PACK,NATIVE,invoke,accept,inspect,NAME,tree
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
T=runpy.run_path(str(ROOT/'r21c/test.py'));rec,image=T['rec'],T['image']
def main(out):
 rows=[]
 def ok(label,c):assert c,label;rows.append((label,'pass'))
 with tempfile.TemporaryDirectory() as td:
  base=pathlib.Path(td);root=base/'manager';root.mkdir(mode=0o700);data=base/'data';data.mkdir(mode=0o700)
  a,b=[accept(invoke(root),root).name for _ in range(2)]
  ok('two unique KH stages',a!=b);ok('no active publication',not (root/'.pz-active').exists())
  kd=ROOT/'r23kd/lifecycle-native';jc=ROOT/'r23jc-abs/launch-active'
  def state(gen,cur,prev=None):return (json.dumps(dict(generation=gen,current=cur,previous=prev),sort_keys=True,separators=(',',':'))+'\n').encode()
  def op(op,want,*args):
   p=sp.run([kd,root,op,*map(str,args)],capture_output=True,timeout=15);ok('KD '+op,(p.returncode,p.stdout,p.stderr)==(0,want,b''))
  def launch(g,n,op,inp=b'',want=b''):
   p=sp.run([jc,root,str(g),n,'store-'+op,data],input=inp,capture_output=True,timeout=15)
   ok('J-C '+op,(p.returncode,p.stdout,p.stderr)==(0,want,b''))
  op('status',state(0,None))
  records=[]
  for g,n,prev in ((0,a,None),(1,b,a)):
   op('activate',state(g+1,n,prev),g,n);op('status',state(g+1,n,prev))
   records.append(rec(g+1,{1:f'native stage {g+1}'.encode()}));launch(g+1,n,'commit',records[-1]);launch(g+1,n,'snapshot',want=image(records))
  op('rollback',state(3,a),2);op('status',state(3,a));op('recover',state(3,a))
  launch(3,a,'check');launch(3,a,'snapshot',want=image(records));ok('journal exact',(data/'versions.pzt').read_bytes()==image(records))
  inspect(root/a);inspect(root/b);ok('two stage trees unchanged',True)
 with tempfile.TemporaryDirectory() as td:
  root=pathlib.Path(td);(root/'sentinel').write_bytes(b'protected');fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);jobs=[]
  try:
   for i in range(16):
    f=tempfile.TemporaryFile();valid=i%2==0;f.write(PACK if valid else PACK[:192]+bytes([PACK[192]^1])+PACK[193:]);f.seek(0)
    p=sp.Popen([NATIVE],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True));jobs.append((p,f,valid))
   names=set()
   for p,f,valid in jobs:
    o,e=p.communicate(timeout=25);f.close()
    if valid:
     ok('concurrent success',p.returncode==0 and not e and NAME.fullmatch(o));name=o.strip().decode();ok('concurrent unique',name not in names);names.add(name);inspect(root/name)
    else:ok('concurrent tampered refusal',(p.returncode,o,e)==(1,b'',b''))
   ok('exact concurrent stage count',set(x.name for x in root.iterdir())==names|{'sentinel'} and len(names)==8)
   ok('concurrent sentinel unchanged',(root/'sentinel').read_bytes()==b'protected')
  finally:
   for p,f,_ in jobs:
    if p.poll() is None:p.kill();p.communicate()
    f.close()
   os.close(fd)
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','result'));w.writerows(rows)
 print(len(rows),'lifecycle/consumer/concurrent assertions passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
