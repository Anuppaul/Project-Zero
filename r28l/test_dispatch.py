"""Real installed native dispatcher integration; public lab oracle only.

Installed delegated tools are sourced exclusively from the verified archive. The
external fixture oracle provides deterministic public laboratory signed
records for actual installed inodes; it never runs in the chroot.
"""
import csv,fcntl,os,pathlib,shutil,stat,struct,subprocess as sp,sys,tempfile,time
from layout import R,ROOT,SELECTORS,P
sys.path.insert(0,str(ROOT/'r28k'))
from catalog import DEST,STAGE,RETAINED,CHASH,MHASH,bundle
from verify_package import validate,verify_installed
# Load the existing independent public lab oracle and profile verifier.
sys.path.insert(0,str(ROOT/'r28h'))
sys.modules.pop('layout',None)
import test as H
sys.path.pop(0)
A,C=H.A,H.C
ROWS=[]
USED=set()
ENV={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin'}
def check(n,ok):assert ok,n;ROWS.append((n,'PASS'))
def wire(b):return b'PZ-BGF/1 linux-x86_64-elf\n'+str(len(b)).encode()+b'\nh'+b.hex().encode()+b'\n'
def invoke(jail,tool,args,data=b'',authorities=(),want=b'',code=0):
 prefix={'dbes-deploy-rc2':'rc2','dbes-deploy':'current','dbes-recovery':'recovery','dbes-transition-11':'transition','dbes-author-lease':'author'}.get(tool.rsplit('/',1)[-1])
 if prefix and tool.startswith('/control/'):
  tool='/dbes-control-run';args=[prefix+'-'+args[0]];authorities=(jail/'control',*authorities)
 if tool=='/dbes-control-run':USED.add(args[0])
 fds=[]
 try:
  for path in authorities:fds.append(os.open(path,os.O_RDONLY|os.O_DIRECTORY))
  assert fds==list(range(3,3+len(fds))),fds
  cmd=['unshare','-Urnpf','--kill-child','chroot',str(jail),tool,*args]
  z=sp.run(cmd,input=data,capture_output=True,env=ENV,pass_fds=tuple(fds),timeout=45)
  assert (z.returncode,z.stdout,z.stderr)==(code,want,b''),(tool,args,z.returncode,z.stdout[:100],z.stderr[:100],want[:100])
  return z.stdout
 finally:
  for fd in reversed(fds):os.close(fd)
def main(path):
 raw,plain,_,_=bundle();files,dirs,_,_=validate(raw,CHASH,MHASH)
 with tempfile.TemporaryDirectory(dir=ROOT,prefix='.r28k-integration-') as td:
  base=pathlib.Path(td);jail=base/'jail';jail.mkdir()
  control=jail/'control';p=jail/'managed';a=jail/'anchor';out=jail/'output'
  for x in (control,p,a,out):x.mkdir(mode=0o700)
  # Bootstrap using the two new static detached tools in a clean jail,
  # no libraries, /proc, /etc or repo checkout mounted.
  for n in ('dbes-control-deploy','dbes-control-recovery'):
   q=jail/n;shutil.copyfile(ROOT/'r28k'/n,q);q.chmod(0o755)
  assert not (jail/'proc').exists() and not (jail/'lib').exists() and not (jail/'etc').exists()
  boot='/dbes-control-deploy';recovery='/dbes-control-recovery'
  for cmd,data,want in [('admit',raw,('ADMITTED '+CHASH+'\n').encode()),('stage',raw,('STAGED '+STAGE+'\n').encode()),('publish',b'',('PUBLISHED '+DEST+'\n').encode()),('inspect',b'',('OBSERVED_PUBLISHED '+DEST+'\n').encode())]:
   invoke(jail,boot,[cmd],data,(control,),want);check('isolated-bootstrap-'+cmd,True)
  cp=control/DEST;root='/control/'+DEST;verify_installed(files,dirs,cp)
  check('isolated-control-installed-exact',True)
  q=jail/'dbes-control-run';shutil.copyfile(R/'dbes-control-run',q);q.chmod(0o755)
  invoke(jail,'/dbes-control-run',['verify'],b'',(control,),('VERIFIED '+MHASH+'\n').encode());check('exact-dispatch-verify',True)
  invoke(jail,'/dbes-control-run',['manifest'],b'',(control,),(cp/'MANIFEST.json').read_bytes());check('exact-dispatch-manifest',True)
  # Discard detached bootstrap copies from runtime jail. Installed tools
  # must work with only their own packaged files and declared OS libs.
  for n in ('dbes-control-deploy','dbes-control-recovery'):(jail/n).unlink()
  for lib in ('/lib64/ld-linux-x86-64.so.2','/lib/x86_64-linux-gnu/libsodium.so.23','/lib/x86_64-linux-gnu/libc.so.6'):
   dst=jail/lib.lstrip('/');dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(lib,dst);dst.chmod(0o755)
  check('minimal-runtime-jail-no-proc-etc-python',not (jail/'proc').exists() and not (jail/'etc').exists() and not (jail/'usr').exists() and not (jail/'bin').exists())
  # Stage and publish baseline and current from bundled exact archives.
  for profile,n in ((A,'dbes-deploy-rc2'),(C,'dbes-deploy')):
   payload=(cp/'payloads'/(profile.DEST+'.tar.gz')).read_bytes()
   tool=root+'/native/'+n
   invoke(jail,tool,['admit'],b'caller input ignored',(p,),('ADMITTED '+profile.CHASH+'\n').encode());check('sealed-admit-'+n,True)
   invoke(jail,tool,['stage'],b'caller input ignored' ,(p,),('STAGED '+profile.STAGE+'\n').encode());check('installed-stage-'+n,True)
   if profile is C:
    # Current installed recovery program sees exact stage; retain, restore.
    stage=p/C.STAGE;st=stage.stat();tk=struct.pack('<QQ',st.st_dev,st.st_ino)
    rec=root+'/native/dbes-recovery';rep=b'PZDBI02\0'+struct.pack('<IIQQII',1,0,st.st_dev,st.st_ino,st.st_mode,0)+bytes(64)
    invoke(jail,rec,['inventory'],b'',(p,),rep);check('installed-payload-recovery-inventory',True)
    invoke(jail,rec,['retain'],tk,(p,),b'RETAINED\n');check('installed-payload-recovery-retain',not stage.exists())
    invoke(jail,rec,['restore'],tk,(p,),b'RESTORED\n');check('installed-payload-recovery-restore',stage.stat().st_ino==st.st_ino)
   invoke(jail,tool,['publish'],b'',(p,),('PUBLISHED '+profile.DEST+'\n').encode());check('installed-publish-'+n,True)
   invoke(jail,tool,['inspect'],b'',(p,),('OBSERVED_PUBLISHED '+profile.DEST+'\n').encode());check('installed-inspect-'+n,True)
  invoke(jail,root+'/native/dbes-deploy',['sync-published'],b'',(p,),('SYNCED '+C.DEST+'\n').encode());check('sync-published',True)
  H.check_tree(p,1);H.check_tree(p,2);check('installed-exact-both-payloads',True)
  trans=root+'/native/dbes-transition-11';lease=root+'/author/dbes-author-lease'
  kr=H.keys(p,a);an=H.anchor(p,a,1,kr)
  invoke(jail,trans,['keyring-bootstrap'],kr+an,(p,a),kr);check('installed-signed-keyring-bootstrap',True)
  s1=H.state(p,1,1);an1=H.anchor(p,a,2,kr,s1)
  invoke(jail,trans,['activate'],s1+an1,(p,a),s1);check('installed-activate-baseline',True)
  invoke(jail,lease,['authority-snapshot'],b'',(p,a),code=1);check('installed-baseline-author-refused',True)
  invoke(jail,trans,['core-version'],b'',(p,a),H.VERSION);check('installed-baseline-sealed-core-version',True)
  legacy=p/A.DEST;legacy_req=(legacy/'r25g/fixtures/forward.pzir').read_bytes();legacy_image=(legacy/'r25g/fixtures/streamdigest-v2.elf').read_bytes()
  invoke(jail,trans,['core-build'],legacy_req,(p,a),legacy_image);check('installed-baseline-sealed-core-build',True)
  s2=H.state(p,2,2,1);an2=H.anchor(p,a,3,kr,s2)
  invoke(jail,trans,['upgrade'],s2+an2,(p,a),s2);check('installed-upgrade-current',True)
  for cmd,want in [('status',s2),('anchor-status',an2),('keyring-status',kr)]:
   invoke(jail,trans,[cmd],b'',(p,a),want);check('transition-'+cmd,True)
  invoke(jail,trans,['core-catalog'],b'',(p,a),(legacy/'r25g/manifest.json').read_bytes());check('core-catalog',True)
  sample=(legacy/'r27a/fixtures/v2.elf').read_bytes()
  report=sp.run([legacy/'r25g/pz-core','inspect'],input=sample,capture_output=True,check=True).stdout
  invoke(jail,trans,['core-inspect'],sample,(p,a),report);check('core-inspect',True)
  invoke(jail,lease,['active-state'],b'',(p,a),s2);check('active-state',True)
  invoke(jail,lease,['authority-snapshot'],b'',(p,a),s2+kr+an2);check('installed-native-authority-snapshot',True)
  current=p/C.DEST;app=(current/'apps/csv-profile').read_bytes();old=(current/'authoring/csv-profile-v1').read_bytes()
  for cmd,name in [('catalog-v1','r26b.pzc'),('catalog-v2','catalog.pzc')]:
   invoke(jail,lease,[cmd],b'',(p,a),(current/'sdk/catalogs'/name).read_bytes());check('installed-'+cmd,True)
  sdk=current/'sdk'
  for q in sorted((sdk/'abi').iterdir()):
   if q.suffix in ('.md','.json'):
    cmd='abi-'+q.name.removesuffix('.json');invoke(jail,lease,[cmd],b'',(p,a),q.read_bytes());check(cmd,True)
  req1=(sdk/'requests/native-relay.pzs').read_bytes();app1=(sdk/'examples/native-relay').read_bytes()
  req2=(current/'authoring/csv-profile-v2.pzs').read_bytes()
  invoke(jail,lease,['build-v1'],req1,(p,a),app1);check('installed-build-v1',True)
  invoke(jail,lease,['build-v2'],req2,(p,a),app);check('installed-build-v2',True)
  # Exact structural report independently from packaged frozen Core.
  core='/managed/'+C.DEST+'/sdk/bin/pz-core'
  direct=sp.run(['unshare','-Urnpf','--kill-child','chroot',str(jail),core,'inspect'],input=app,capture_output=True,env=ENV,timeout=30)
  assert direct.returncode==0 and direct.stdout[:8]==b'PZINSP01' and not direct.stderr
  invoke(jail,lease,['inspect'],app,(p,a),direct.stdout);check('installed-inspect',True)
  patch=(current/'authoring/forward.pzp').read_bytes()
  invoke(jail,lease,['patch'],patch,(p,a),app);check('installed-forward-patch',True)
  invoke(jail,lease,['patch'],(current/'authoring/reverse.pzp').read_bytes(),(p,a),old);check('installed-reverse-patch',True)
  invoke(jail,lease,['check-output'],b'',(p,a,out),b'OUTPUT_OK\n');check('installed-output-authority',True)
  invoke(jail,lease,['receive'],wire(app),(p,a,out),b'');q=out/'candidate';check('installed-native-receive',q.read_bytes()==app and stat.S_IMODE(q.stat().st_mode)==0o600);q.unlink()
  invoke(jail,lease,['check-output'],b'',(p,a,p),code=1);check('installed-managed-output-refusal',True)
  # Explicit test harness execution of a known frozen published app,
  # separate from authoring (the author gateway never executes input).
  invoke(jail,'/managed/'+C.DEST+'/apps/csv-profile',[],b'a,b\n"",c\n',(),b'{"bytes":9,"rows":2,"fields":4,"empty_fields":1,"quoted_fields":1,"min_columns":2,"max_columns":2,"ragged_rows":0}\n');check('installed-frozen-CSV-app',True)
  # Installed native tool really begins reading; holding back the
  # remaining bytes tests lifecycle conflict after tool exec.
  s3=H.state(p,3,1);an3=H.anchor(p,a,4,kr,s3)
  cd=os.open(control,os.O_DIRECTORY);fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY);assert (cd,fd,ad)==(3,4,5)
  rd,wr=os.pipe();os.write(wr,req2[:1]);child=None
  try:
   child=sp.Popen(['unshare','-Urnpf','--kill-child','chroot',str(jail),'/dbes-control-run','author-build-v2'],stdin=rd,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(cd,fd,ad),env=ENV)
   for _ in range(5000):
    unread=struct.unpack('i',fcntl.ioctl(rd,0x541b,struct.pack('i',0)))[0]
    assert child.poll() is None
    if unread==0:break
    time.sleep(.003)
   else:raise AssertionError('installed leased tool did not consume byte')
   # Dispatcher has handed off execution; control lease ends, while the installed author retains active authority.
   for lockpath in (control,cp):
    lf=os.open(lockpath,os.O_DIRECTORY)
    try:fcntl.flock(lf,fcntl.LOCK_EX|fcntl.LOCK_NB)
    finally:os.close(lf)
   check('control-lease-released-after-exec',True)
   z=sp.run(['unshare','-Urnpf','--kill-child','chroot',str(jail),'/dbes-control-run','transition-rollback'],input=s3+an3,capture_output=True,pass_fds=(cd,fd,ad),env=ENV,timeout=30)
   assert (z.returncode,z.stdout,z.stderr)==(1,b'',b'');check('installed-native-lease-blocks-rollback',True)
   os.close(rd);rd=None;remaining=memoryview(req2)[1:]
   while remaining:remaining=remaining[os.write(wr,remaining):]
   os.close(wr);wr=None;o,e=child.communicate(timeout=30);assert (child.returncode,o,e)==(0,app,b'');check('installed-leased-build-completes',True)
  finally:
   if child and child.poll() is None:child.kill();child.wait()
   if rd is not None:os.close(rd)
   if wr is not None:os.close(wr)
   os.close(ad);os.close(fd);os.close(cd)
  invoke(jail,trans,['rollback'],s3+an3,(p,a),s3);check('installed-rollback-after-tool-exit',True)
  invoke(jail,lease,['build-v2'],req2,(p,a),code=1);check('installed-author-refuses-rolled-back-profile',True)
  s4=H.state(p,4,2,1);an4=H.anchor(p,a,5,kr,s4)
  invoke(jail,trans,['upgrade'],s4+an4,(p,a),s4);check('installed-repeat-upgrade',True)
  kr2=H.keys(p,a,2,((1,1,'A'),(2,1,'B')));an5=H.anchor(p,a,6,kr2,s4)
  invoke(jail,trans,['keyring-update'],kr2+an5,(p,a),kr2);check('signed-rotation',True)
  invoke(jail,lease,['authority-snapshot'],b'',(p,a),s4+kr2+an5);check('rotated-snapshot',True)
  s5=H.state(p,5,1,0,2,'B');an6=H.anchor(p,a,7,kr2,s5)
  invoke(jail,trans,['rollback'],s5+an6,(p,a),s5)
  s6=H.state(p,6,0,0,2,'B');an7=H.anchor(p,a,8,kr2,s6)
  invoke(jail,trans,['rollback'],s6+an7,(p,a),s6);check('signed-deactivation',True)
  invoke(jail,lease,['catalog-v2'],b'',(p,a),code=1)
  assert USED==set(SELECTORS),(set(SELECTORS)-USED,USED-set(SELECTORS));check('every-selector-exercised',True)
  H.check_tree(p,1);H.check_tree(p,2);verify_installed(files,dirs,cp);check('all-final-trees-exact',True)
 with path.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'dispatcher integration groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
