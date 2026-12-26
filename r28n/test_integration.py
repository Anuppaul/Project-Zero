"""Actual native-installed overlay, no checkout host module execution.

External R28-M test driver replays the unchanged 87 + 53 group matrices
using *installed* host scripts and installed exact R28-L dispatcher.
"""
import csv,os,pathlib,subprocess as sp,sys,tempfile
from overlay_catalog import R,ROOT,DEST,STAGE,CHASH,MHASH,bundle
from verify_package import validate,verify_installed,COMPAT,K
ROWS=[]
def check(n,v):assert v,n;ROWS.append((n,'PASS'))
def boot(parent,exe,cmd,data=b'',want=None,code=0):
 fd=os.open(parent,os.O_DIRECTORY)
 try:
  assert fd==3
  z=sp.run([exe,cmd],input=data,capture_output=True,pass_fds=(fd,),timeout=40)
  assert z.returncode==code and not z.stderr and (want is None or z.stdout==want),(cmd,z.returncode,z.stdout,z.stderr)
 finally:os.close(fd)
 return z.stdout
HARNESS="""
import pathlib,sys
overlay=pathlib.Path(sys.argv[1]);root=pathlib.Path(sys.argv[2]);out=pathlib.Path(sys.argv[3])
sys.path[:0]=[str(overlay/'host'),str(root/'r28m')]
import test_host as H
import author,host_gate,transport
for module in (author,host_gate,transport):
 assert pathlib.Path(module.__file__).parent==overlay/'host'
assert host_gate.DEFAULT_GATE==overlay/'r28l/dbes-control-run'
H.R=overlay/'host';H.DISPATCH=overlay/'r28l/dbes-control-run'
H.main(out/'installed-host-cases.csv')
import test_security as S
assert S.author is author and S.host_gate is host_gate and S.T is H
S.main(out/'installed-security-cases.csv')
"""
def main(output):
 raw,_,_,_=bundle();files,dirs,_,_=validate(raw,CHASH,MHASH)
 overlay_boot=R/'dbes-host-overlay-deploy'
 control_boot=ROOT/'r28k/dbes-control-deploy'
 controlraw=(ROOT/'r28k/dist'/COMPAT['control_archive']).read_bytes()
 cf,cd,_,_=K.validate(controlraw,COMPAT['control_archive_sha256'],COMPAT['control_manifest_sha256'])
 with tempfile.TemporaryDirectory(prefix='.r28n-installed-',dir=ROOT) as td:
  base=pathlib.Path(td);p=base/'overlay-parent';p.mkdir(mode=0o700)
  # Real coexistence in a shared administrative parent, not a shared final root.
  boot(p,control_boot,'stage',controlraw);boot(p,control_boot,'publish')
  control=p/K.DEST;K.verify_installed(cf,cd,control);check('native-control-installed-before-overlay',True)
  boot(p,overlay_boot,'admit',raw,('ADMITTED '+CHASH+'\n').encode());check('native-overlay-admit',True)
  boot(p,overlay_boot,'stage',raw,('STAGED '+STAGE+'\n').encode());check('native-overlay-stage',True)
  boot(p,overlay_boot,'publish',want=('PUBLISHED '+DEST+'\n').encode());overlay=p/DEST
  boot(p,overlay_boot,'inspect',want=('OBSERVED_PUBLISHED '+DEST+'\n').encode());check('native-overlay-published-exact',True)
  boot(p,control_boot,'inspect',want=('OBSERVED_PUBLISHED '+K.DEST+'\n').encode())
  K.verify_installed(cf,cd,control);verify_installed(files,dirs,overlay);check('coexisting-native-domains-unchanged',True)
  # Verify actual code and exact case replay from installed overlay.
  replay=base/'replay';replay.mkdir(mode=0o700)
  z=sp.run([sys.executable,'-I','-B','-c',HARNESS,str(overlay),str(ROOT),str(replay)],capture_output=True,timeout=180)
  if z.returncode!=0:sys.stderr.buffer.write(z.stderr);sys.stdout.buffer.write(z.stdout);raise AssertionError('installed host test replay refused')
  # Existing external case names/results must be exactly preserved.
  for name,count in [('host',87),('security',53)]:
   a=(replay/('installed-'+name+'-cases.csv')).read_bytes();b=(ROOT/'r28m'/(name+'-cases.csv')).read_bytes()
   check('installed-'+name+'-case-evidence-exact',a==b and len(a.splitlines())==count+1)
   (output.parent/('installed-'+name+'-cases.csv')).write_bytes(a)
  check('installed-modules-and-dispatcher-used',True)
  # Native bootstrap must refuse tampered installed Python before execution.
  q=overlay/'host/author.py';b=q.read_bytes();q.write_bytes(bytes([b[0]^1])+b[1:])
  try:
   boot(p,overlay_boot,'inspect',code=1,want=b'');boot(p,overlay_boot,'sync-published',code=1,want=b'')
   check('native-installed-host-source-corruption-refused',True)
  finally:q.write_bytes(b)
  boot(p,overlay_boot,'sync-published',want=('SYNCED '+DEST+'\n').encode())
  verify_installed(files,dirs,overlay);K.verify_installed(cf,cd,control);check('final-no-overlay-or-control-residue',True)
 with output.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'installed overlay integration groups PASS; 140 exact installed R28-M groups replayed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
