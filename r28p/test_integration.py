"""External end-to-end tests using only native-installed trusted launch code."""
import csv,pathlib,subprocess as sp,sys,tempfile
from test_native import invoke,snap,COMP,INSTALL,NATIVE,DEST,STAGE,CHASH,MHASH
from verify_package import R,ROOT,COMPAT,validate,verify_installed,verify_upstream,OVERLAY_ARCHIVE,N,K
ROWS=[]
def check(n,v):assert v,n;ROWS.append((n,'PASS'))
def boot(p,exe,cmd,data=b'',want=None,code=0):
 z=invoke(p,exe,[cmd],data)
 assert z.returncode==code and not z.stderr and (want is None or z.stdout==want),(cmd,z)
 return z.stdout
HARNESS="""
import pathlib,sys
kit,root,out=map(pathlib.Path,sys.argv[1:])
sys.path.insert(0,str(root/'r28o'))
import test_host as T
# The checkout import is used only to initialize the frozen external test
# driver's fixture paths; all launcher calls are redirected before any run.
sys.modules.pop('host_launch')
sys.path.insert(0,str(kit/'launch'))
import host_launch as L
assert pathlib.Path(L.__file__)==kit/'launch/host_launch.py'
assert L.GATE==kit/'launch/dbes-host-overlay-admit'
T.R=kit/'launch';T.L=L
T.main(out/'installed-host-cases.csv')
import test_loader as S
assert S.L is L and S.T is T
S.main(out/'installed-loader-cases.csv')
"""
def main(output):
 f,d,_,_=validate(COMP,CHASH,MHASH)
 oa=(ROOT/'r28n/dist'/OVERLAY_ARCHIVE).read_bytes();ca=(ROOT/'r28k/dist'/COMPAT['control_archive']).read_bytes()
 verify_upstream(oa,ca)
 of,od,_,_=N.validate(oa,COMPAT['overlay_archive_sha256'],COMPAT['overlay_manifest_sha256'])
 cf,cd,_,_=K.validate(ca,COMPAT['control_archive_sha256'],COMPAT['control_manifest_sha256'])
 with tempfile.TemporaryDirectory(prefix='.r28p-installed-',dir=ROOT) as td:
  p=pathlib.Path(td)/'admin';p.mkdir(mode=0o700)
  for exe,raw,name in ((ROOT/'r28k/dbes-control-deploy',ca,K.DEST),(ROOT/'r28n/dbes-host-overlay-deploy',oa,N.DEST)):
   boot(p,exe,'stage',raw);boot(p,exe,'publish');boot(p,exe,'inspect',want=('OBSERVED_PUBLISHED '+name+'\n').encode())
  before=snap(p);boot(p,INSTALL,'admit',COMP,('ADMITTED '+CHASH+'\n').encode());check('kit-admission-read-only',snap(p)==before)
  boot(p,INSTALL,'stage',COMP,('STAGED '+STAGE+'\n').encode());verify_installed(f,d,p/STAGE);check('kit-native-stage-exact',True)
  boot(p,INSTALL,'publish',want=('PUBLISHED '+DEST+'\n').encode());kit=p/DEST
  boot(p,INSTALL,'inspect',want=('OBSERVED_PUBLISHED '+DEST+'\n').encode());verify_installed(f,d,kit);check('kit-native-publish-exact',True)
  boot(p,INSTALL,'sync-published',want=('SYNCED '+DEST+'\n').encode());check('kit-native-resync',True)
  K.verify_installed(cf,cd,p/K.DEST);N.verify_installed(of,od,p/N.DEST);check('three-independent-native-domains',all(snap(p)[n]==v for n,v in before.items()))
  command=[sys.executable,'-I','-B',str(kit/'launch/host_launch.py'),'--overlay-parent',str(p),'verify']
  z=sp.run(command,capture_output=True,timeout=40);assert z.returncode==0 and not z.stderr,z;check('installed-launcher-actual-native-admission',True)
  q=kit/'launch/host_launch.py';b=q.read_bytes();q.write_bytes(b+b'x')
  try:boot(p,INSTALL,'inspect',want=b'',code=1);check('modified-installed-launcher-native-refusal',True)
  finally:q.write_bytes(b)
  # Never execute the modified launcher. Recheck exact files before replay.
  verify_installed(f,d,kit)
  z=sp.run([sys.executable,'-I','-B','-c',HARNESS,str(kit),str(ROOT),str(output.parent)],timeout=300)
  assert z.returncode==0
  for n in ('host','loader'):
   check('installed-'+n+'-frozen-matrix-identical',(output.parent/('installed-'+n+'-cases.csv')).read_bytes()==(ROOT/'r28o'/ (n+'-cases.csv')).read_bytes())
  verify_installed(f,d,kit);N.verify_installed(of,od,p/N.DEST);K.verify_installed(cf,cd,p/K.DEST)
  check('all-installed-trees-exact-no-cache',True)
 with output.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'launch kit integration groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]).absolute())
