"""Real installed native and optional host integration; public lab oracle only.

No repository executable is used as the installed control tool. The
external fixture oracle provides deterministic public laboratory signed
records for actual installed inodes; it never runs in the chroot.
"""
import asyncio,base64,csv,fcntl,hashlib,json,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile,time
from catalog import R,ROOT,DEST,STAGE,RETAINED,CHASH,MHASH,bundle
from verify_package import validate,verify_installed
# Load the existing independent public lab oracle and profile verifier.
sys.path.insert(0,str(ROOT/'r28h'))
import test as H
sys.path.pop(0)
A,C=H.A,H.C
ROWS=[]
ENV={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin'}
def check(n,ok):assert ok,n;ROWS.append((n,'PASS'))
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode()
def wire(b):return b'PZ-BGF/1 linux-x86_64-elf\n'+str(len(b)).encode()+b'\nh'+b.hex().encode()+b'\n'
def invoke(jail,tool,args,data=b'',authorities=(),want=b'',code=0):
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
   q=jail/n;shutil.copyfile(R/n,q);q.chmod(0o755)
  assert not (jail/'proc').exists() and not (jail/'lib').exists() and not (jail/'etc').exists()
  boot='/dbes-control-deploy';recovery='/dbes-control-recovery'
  for cmd,data,want in [('admit',raw,('ADMITTED '+CHASH+'\n').encode()),('stage',raw,('STAGED '+STAGE+'\n').encode()),('publish',b'',('PUBLISHED '+DEST+'\n').encode()),('inspect',b'',('OBSERVED_PUBLISHED '+DEST+'\n').encode())]:
   invoke(jail,boot,[cmd],data,(control,),want);check('isolated-bootstrap-'+cmd,True)
  cp=control/DEST;root='/control/'+DEST;verify_installed(files,dirs,cp)
  check('isolated-control-installed-exact',True)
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
   invoke(jail,tool,['stage'],payload,(p,),('STAGED '+profile.STAGE+'\n').encode());check('installed-stage-'+n,True)
   if profile is C:
    # Current installed recovery program sees exact stage; retain, restore.
    stage=p/C.STAGE;st=stage.stat();tk=struct.pack('<QQ',st.st_dev,st.st_ino)
    rec=root+'/native/dbes-recovery';rep=b'PZDBI02\0'+struct.pack('<IIQQII',1,0,st.st_dev,st.st_ino,st.st_mode,0)+bytes(64)
    invoke(jail,rec,['inventory'],b'',(p,),rep);check('installed-payload-recovery-inventory',True)
    invoke(jail,rec,['retain'],tk,(p,),b'RETAINED\n');check('installed-payload-recovery-retain',not stage.exists())
    invoke(jail,rec,['restore'],tk,(p,),b'RESTORED\n');check('installed-payload-recovery-restore',stage.stat().st_ino==st.st_ino)
   invoke(jail,tool,['publish'],b'',(p,),('PUBLISHED '+profile.DEST+'\n').encode());check('installed-publish-'+n,True)
   invoke(jail,tool,['inspect'],b'',(p,),('OBSERVED_PUBLISHED '+profile.DEST+'\n').encode());check('installed-inspect-'+n,True)
  H.check_tree(p,1);H.check_tree(p,2);check('installed-exact-both-payloads',True)
  trans=root+'/native/dbes-transition-11';lease=root+'/author/dbes-author-lease'
  kr=H.keys(p,a);an=H.anchor(p,a,1,kr)
  before=H.snapshot(p,a)
  for step,want in [('bootstrap',kr+an),('activate-baseline',H.state(p,1,1)+H.anchor(p,a,2,kr,H.state(p,1,1))),('activate-current',H.state(p,1,2)+H.anchor(p,a,2,kr,H.state(p,1,2))),('upgrade-current',H.state(p,2,2,1)+H.anchor(p,a,3,kr,H.state(p,2,2,1))),('rollback-baseline',H.state(p,3,1)+H.anchor(p,a,4,kr,H.state(p,3,1))),('deactivate-baseline',H.state(p,4,0)+H.anchor(p,a,5,kr,H.state(p,4,0))),('deactivate-current-only',H.state(p,2,0)+H.anchor(p,a,3,kr,H.state(p,2,0)))]:
   z=sp.run([sys.executable,'-B',R/'lab_records.py','--parent',p,'--anchor',a,step],capture_output=True,env=ENV,timeout=30)
   check('external-public-lab-fixture-'+step,(z.returncode,z.stdout,z.stderr)==(0,want,b''))
  check('external-lab-fixture-no-authority-mutation',H.snapshot(p,a)==before)
  invoke(jail,trans,['keyring-bootstrap'],kr+an,(p,a),kr);check('installed-signed-keyring-bootstrap',True)
  s1=H.state(p,1,1);an1=H.anchor(p,a,2,kr,s1)
  invoke(jail,trans,['activate'],s1+an1,(p,a),s1);check('installed-activate-baseline',True)
  invoke(jail,lease,['authority-snapshot'],b'',(p,a),code=1);check('installed-baseline-author-refused',True)
  invoke(jail,trans,['core-version'],b'',(p,a),H.VERSION);check('installed-baseline-sealed-core-version',True)
  legacy=p/A.DEST;legacy_req=(legacy/'r25g/fixtures/forward.pzir').read_bytes();legacy_image=(legacy/'r25g/fixtures/streamdigest-v2.elf').read_bytes()
  invoke(jail,trans,['core-build'],legacy_req,(p,a),legacy_image);check('installed-baseline-sealed-core-build',True)
  s2=H.state(p,2,2,1);an2=H.anchor(p,a,3,kr,s2)
  invoke(jail,trans,['upgrade'],s2+an2,(p,a),s2);check('installed-upgrade-current',True)
  invoke(jail,lease,['authority-snapshot'],b'',(p,a),s2+kr+an2);check('installed-native-authority-snapshot',True)
  current=p/C.DEST;app=(current/'apps/csv-profile').read_bytes();old=(current/'authoring/csv-profile-v1').read_bytes()
  for cmd,name in [('catalog-v1','r26b.pzc'),('catalog-v2','catalog.pzc')]:
   invoke(jail,lease,[cmd],b'',(p,a),(current/'sdk/catalogs'/name).read_bytes());check('installed-'+cmd,True)
  sdk=current/'sdk'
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
  fd=os.open(p,os.O_DIRECTORY);ad=os.open(a,os.O_DIRECTORY);assert (fd,ad)==(3,4)
  rd,wr=os.pipe();os.write(wr,req2[:1]);child=None
  try:
   child=sp.Popen(['unshare','-Urnpf','--kill-child','chroot',str(jail),lease,'build-v2'],stdin=rd,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(fd,ad),env=ENV)
   for _ in range(5000):
    unread=struct.unpack('i',fcntl.ioctl(rd,0x541b,struct.pack('i',0)))[0]
    assert child.poll() is None
    if unread==0:break
    time.sleep(.003)
   else:raise AssertionError('installed leased tool did not consume byte')
   z=sp.run(['unshare','-Urnpf','--kill-child','chroot',str(jail),trans,'rollback'],input=s3+an3,capture_output=True,pass_fds=(fd,ad),env=ENV,timeout=30)
   assert (z.returncode,z.stdout,z.stderr)==(1,b'',b'');check('installed-native-lease-blocks-rollback',True)
   os.close(rd);rd=None;remaining=memoryview(req2)[1:]
   while remaining:remaining=remaining[os.write(wr,remaining):]
   os.close(wr);wr=None;o,e=child.communicate(timeout=30);assert (child.returncode,o,e)==(0,app,b'');check('installed-leased-build-completes',True)
  finally:
   if child and child.poll() is None:child.kill();child.wait()
   if rd is not None:os.close(rd)
   if wr is not None:os.close(wr)
   os.close(ad);os.close(fd)
  invoke(jail,trans,['rollback'],s3+an3,(p,a),s3);check('installed-rollback-after-tool-exit',True)
  invoke(jail,lease,['build-v2'],req2,(p,a),code=1);check('installed-author-refuses-rolled-back-profile',True)
  s4=H.state(p,4,2,1);an4=H.anchor(p,a,5,kr,s4)
  invoke(jail,trans,['upgrade'],s4+an4,(p,a),s4);check('installed-repeat-upgrade',True)
  # Host is optional and tested outside the minimal native jail using
  # its installed exact scripts, not checkout scripts.
  async def host():
   from mcp import ClientSession,StdioServerParameters
   from mcp.client.stdio import stdio_client
   cli=sp.run([sys.executable,'-BS',cp/'author/author.py','--parent',p,'--anchor',a,'--version','2','contract'],capture_output=True,timeout=60)
   assert cli.returncode==0 and not cli.stderr
   d=json.loads(cli.stdout);check('installed-host-cli-contract-receipt',len(d['catalog_entries'])==20 and d['authority_snapshot_sha256']==sha(s4+kr+an4))
   params=StdioServerParameters(command=sys.executable,args=['-B',str(cp/'author/server.py'),'--parent',str(p),'--anchor',str(a),'--out',str(out)])
   async with stdio_client(params) as (rd,wr):
    async with ClientSession(rd,wr) as session:
     await session.initialize();tools=await session.list_tools()
     check('installed-MCP-exact-ten-tools',{x.name for x in tools.tools}=={f'pz_author{v}_{n}' for v in ('','_v2') for n in ('contract','build','validate','repair','save')})
     async def call(name,args={}):
      r=await session.call_tool(name,args);assert not r.isError,(name,r)
      return r.structuredContent or json.loads(r.content[0].text)
     for pre,v,b,req,count in [('pz_author',1,app1,req1,11),('pz_author_v2',2,app,req2,20)]:
      d=await call(pre+'_contract');check('installed-MCP-'+pre+'-contract',len(d['catalog_entries'])==count and d['authority_snapshot_sha256']==sha(s4+kr+an4))
      r=await call(pre+'_build',{'request_b64':b64(req)});check('installed-MCP-'+pre+'-build',r['ok'] and not r['executed'] and base64.b64decode(r['image_b64'])==b)
      r=await call(pre+'_validate',{'image_b64':b64(b)});check('installed-MCP-'+pre+'-validate',r['ok'] and r['sha256']==sha(b))
      r=await call(pre+'_repair',{'patch_b64':b64(patch),'before_sha256':sha(old),'after_sha256':sha(app)});check('installed-MCP-'+pre+'-repair',r['ok'] and base64.b64decode(r['image_b64'])==app)
      args={'image_b64':b64(b),'sha256':sha(b)};r=await call(pre+'_save',args);q=out/(sha(b)+'.elf')
      check('installed-MCP-'+pre+'-save',r['ok'] and not r['executed'] and q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600)
      r=await call(pre+'_save',args);check('installed-MCP-'+pre+'-duplicate-refusal',not r['ok']);q.unlink()
     # Host in a real MCP session sees actual authority change from native
     # isolated transition tool after all host leases have ended.
     kr2=H.keys(p,a,2,((1,1,'A'),(2,1,'B')));an5=H.anchor(p,a,6,kr2,s4)
     z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" keyring-update','transition',p,a,cp/'native/dbes-transition-11'],input=kr2+an5,capture_output=True,env=ENV,timeout=40);assert (z.returncode,z.stdout,z.stderr)==(0,kr2,b'')
     r=await call('pz_author_v2_validate',{'image_b64':b64(app)});check('installed-MCP-rotated-snapshot',r['ok'] and r['authority_state_sha256']==sha(s4) and r['authority_snapshot_sha256']==sha(s4+kr2+an5))
     # The signed previous slot requires rollback to the baseline before
     # deactivation; preserve R28-H lifecycle semantics.
     s5=H.state(p,5,1,0,2,'B');an6=H.anchor(p,a,7,kr2,s5)
     z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" rollback','transition',p,a,cp/'native/dbes-transition-11'],input=s5+an6,capture_output=True,env=ENV,timeout=40);assert (z.returncode,z.stdout,z.stderr)==(0,s5,b''),(z.returncode,z.stderr)
     r=await call('pz_author_v2_contract');check('installed-open-MCP-baseline-rollback-refusal',not r['ok'])
     s6=H.state(p,6,0,0,2,'B');an7=H.anchor(p,a,8,kr2,s6)
     z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" rollback','transition',p,a,cp/'native/dbes-transition-11'],input=s6+an7,capture_output=True,env=ENV,timeout=40);assert (z.returncode,z.stdout,z.stderr)==(0,s6,b''),(z.returncode,z.stderr)
     r=await call('pz_author_v2_contract');check('installed-open-MCP-deactivation-refusal',not r['ok'])
  asyncio.run(host())
  H.check_tree(p,1);H.check_tree(p,2);verify_installed(files,dirs,cp)
  check('final-installed-control-and-both-payloads-exact',True);check('no-host-output-residue',not list(out.iterdir()))
  check('no-procfs-or-repo-runtime-required',not (jail/'proc').exists() and not (jail/'workspace').exists())
 with path.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'installed end-to-end case groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
