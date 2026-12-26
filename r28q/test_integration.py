"""Real native release dispatch to installed payload activation and CLI/MCP.
Frozen external R28-O test matrices, with setup redirected to new native route.
"""
import csv,pathlib,subprocess as sp,sys,tempfile
from delivery import R,ROOT,assemble,verify,PLANES,P,N,K
from test_native import EXE,cmd,msg
HARNESS=r"""
import importlib.util,pathlib,subprocess as sp,sys
root,release,out=map(pathlib.Path,sys.argv[1:])
sys.path.insert(0,str(root/'r28o'))
import test_host as T
exe=root/'r28q/dbes-release-run'
def dispatch(p,selector,code=0,want=None,data=b''):
 z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" "$4"','release',p,release,exe,selector],input=data,capture_output=True,timeout=60,env=T.H.ENV)
 assert z.returncode==code and not z.stderr and (want is None or z.stdout==want),(selector,z)
 return z.stdout
def setup(base):
 c=base/'administrative';p=base/'managed';a=base/'anchor';o=base/'out'
 for d in (c,p,a,o):d.mkdir(mode=0o700)
 for plane in ('control','overlay','launch'):
  dispatch(c,plane+'-admit');dispatch(c,plane+'-stage');dispatch(c,plane+'-publish');dispatch(c,plane+'-inspect')
 overlay=c/T.O.DEST;kit=c/'project-zero-dbes-host-launch-kit-1.1.0-lab.1-linux-x86_64'
 # Load ONLY the freshly installed trusted launcher after native inspect.
 loc=kit/'launch/host_launch.py'
 spec=importlib.util.spec_from_file_location('host_launch',loc)
 L=importlib.util.module_from_spec(spec);sys.modules['host_launch']=L;spec.loader.exec_module(L)
 assert pathlib.Path(L.__file__)==loc and L.GATE==kit/'launch/dbes-host-overlay-admit'
 T.R=kit/'launch';T.L=L
 if 'test_loader' in sys.modules:sys.modules['test_loader'].L=L
 gate=overlay/'r28l/dbes-control-run'
 for selector in ('rc2-stage','rc2-publish','current-stage','current-publish'):T.invoke(c,p,a,gate,selector,b'')
 k=T.H.keys(p,a);an=T.H.anchor(p,a,1,k)
 T.invoke(c,p,a,gate,'transition-keyring-bootstrap',k+an,k)
 s=T.H.state(p,1,2);an=T.H.anchor(p,a,2,k,s)
 T.invoke(c,p,a,gate,'transition-activate',s+an,s)
 T.invoke(c,p,a,gate,'transition-status',b'',s)
 T.invoke(c,p,a,gate,'transition-core-version',b'',T.H.VERSION)
 return c,p,a,o,overlay,k,an,s
def boot(p,old,selector,data=b'',code=0,want=None):
 assert old.name=='dbes-host-overlay-deploy'
 return dispatch(p,'overlay-'+selector,code,want,data)
T.setup=setup;T.boot=boot
T.main(out/'installed-host-cases.csv')
# The first fixture may be deleted; loader setup refreshes its module from a
# second independently installed native set before any of its operations.
import test_loader as S
assert S.T is T
S.main(out/'installed-loader-cases.csv')
"""
ROWS=[]
def check(n,v=True):assert v,n;ROWS.append((n,'PASS'))
def main(out):
 with tempfile.TemporaryDirectory(dir=ROOT,prefix='.r28q-e2e-') as td:
  base=pathlib.Path(td);r=base/'release';p=base/'admin';p.mkdir(mode=0o700);assemble(r);raw=verify(r)
  cmd(p,r,'verify',msg('VERIFIED',P.sha(raw['DELIVERY.json'])));check('native-release-admission')
  for plane,(_,archive,h,m,_) in PLANES.items():
   mod={'control':K,'overlay':N,'launch':P}[plane]
   s='.pz-'+PLANES[plane][0]+'-stage-1.1.0-lab.1'
   cmd(p,r,plane+'-stage',msg('STAGED',s));cmd(p,r,plane+'-publish',msg('PUBLISHED',mod.DEST));cmd(p,r,plane+'-inspect',msg('OBSERVED_PUBLISHED',mod.DEST))
   f,d,_,_=mod.validate(raw[archive],h,m);mod.verify_installed(f,d,p/mod.DEST);check('clean-installed-'+plane)
  # Actual installed native admitter plus trusted optional host launcher.
  launch=p/P.DEST/'launch/host_launch.py';z=sp.run([sys.executable,'-I','-B',str(launch),'--overlay-parent',str(p),'verify'],capture_output=True,timeout=40)
  check('installed-launch-kit-verify',z.returncode==0 and not z.stderr)
  z=sp.run([sys.executable,'-I','-B','-c',HARNESS,str(ROOT),str(r),str(out.parent)],timeout=330);assert z.returncode==0
  for name in ('host','loader'):
   check('unified-installed-'+name+'-matrix-identical',(out.parent/('installed-'+name+'-cases.csv')).read_bytes()==(ROOT/'r28o'/(name+'-cases.csv')).read_bytes())
  verify(r);check('release-set-byte-exact-after-signed-lifecycle-and-MCP')
  for plane,(_,archive,h,m,_) in PLANES.items():
   mod={'control':K,'overlay':N,'launch':P}[plane];f,d,_,_=mod.validate(raw[archive],h,m);mod.verify_installed(f,d,p/mod.DEST)
  check('all-three-final-trees-remain-exact')
 with out.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(('case','result'));w.writerows(ROWS)
 print(len(ROWS),'unified installed integration groups PASS; 74 frozen groups replayed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]).absolute())
