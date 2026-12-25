"""External native lifecycle/consumer and sync-error checkpoint integration."""
import csv,fcntl,json,os,pathlib,runpy,shutil,subprocess as sp,sys,tempfile
from test import PACK,NATIVE,WORK,invoke,good,refused,marker,quarantine,tree,inspect
from layout import layout
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
T=runpy.run_path(str(ROOT/'r21c/test.py'));rec,image=T['rec'],T['image']
def main(out):
 rows=[]
 def ok(label,c=True):assert c,label;rows.append((label,'pass'))
 with tempfile.TemporaryDirectory() as d:
  base=pathlib.Path(d);parent=base/'manager';parent.mkdir(mode=0o700);data=base/'data';data.mkdir(mode=0o700)
  a,b=[good(invoke(parent),parent).name for _ in range(2)]
  ok('two synchronized private stages',a!=b and not (parent/'.pz-active').exists())
  kd=ROOT/'r23kd/lifecycle-native';jc=ROOT/'r23jc-abs/launch-active'
  def state(g,c,p=None):return (json.dumps(dict(generation=g,current=c,previous=p),sort_keys=True,separators=(',',':'))+'\n').encode()
  def op(op,want,*args):
   p=sp.run([kd,parent,op,*map(str,args)],capture_output=True,timeout=15);ok('KD '+op,(p.returncode,p.stdout,p.stderr)==(0,want,b''))
  def launch(g,n,op,inp=b'',want=b''):
   p=sp.run([jc,parent,str(g),n,'store-'+op,data],input=inp,capture_output=True,timeout=15);ok('J-C '+op,(p.returncode,p.stdout,p.stderr)==(0,want,b''))
  op('status',state(0,None));records=[]
  for g,n,prev in ((0,a,None),(1,b,a)):
   op('activate',state(g+1,n,prev),g,n);op('status',state(g+1,n,prev))
   records.append(rec(g+1,{1:f'synchronized {g+1}'.encode()}));launch(g+1,n,'commit',records[-1]);launch(g+1,n,'snapshot',want=image(records))
  # Interrupted KI workspace recovery while both current and previous stages referenced.
  active=(parent/'.pz-active').read_bytes();refused(invoke(parent,data=b''));q=quarantine(parent);ok('active pointer unchanged during quarantine',(parent/'.pz-active').read_bytes()==active);shutil.rmtree(q)
  op('rollback',state(3,a),2);op('status',state(3,a));op('recover',state(3,a));launch(3,a,'check');launch(3,a,'snapshot',want=image(records));ok('journal exact',(data/'versions.pzt').read_bytes()==image(records))
  inspect(parent/a);inspect(parent/b);ok('both exact stage trees preserved')
 with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as p:
  parent=pathlib.Path(d);(parent/'sentinel').write_bytes(b'preserve');before=tree(parent);probes=pathlib.Path(p)
  for label in ('fail-marker-sync','fail-file-sync','fail-stage-sync','fail-source-sync','fail-destination-sync','fail-retired-sync','fail-recovery-sync'):
   exe=probes/label;exe.write_bytes(layout(label));exe.chmod(0o755)
   if label=='fail-recovery-sync':
    refused(invoke(parent,data=b''));b=marker(parent);snap=tree(parent/WORK);refused(invoke(parent,'recover',b'',exe=exe));q=parent/('.pz-ki-quarantine-'+b[40:56].hex());ok(label+' preserved',tree(q)==snap);shutil.rmtree(q)
   else:
    refused(invoke(parent,exe=exe))
    tops=list(parent.glob('.pz-stage-*'))
    post=label in ('fail-source-sync','fail-destination-sync','fail-retired-sync')
    ok(label+' no premature transfer',len(tops)==int(post))
    if post:inspect(tops[0])
    if (parent/WORK).exists():q=quarantine(parent);shutil.rmtree(q)
    for r in parent.glob('.pz-ki-retired-*'):shutil.rmtree(r)
    for t in tops:shutil.rmtree(t)
   ok(label+' no unrelated damage',tree(parent)==before)
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','result'));w.writerows(rows)
 print(len(rows),'lifecycle/consumer and explicit fsync error assertions passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
