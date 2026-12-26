"""External CLI and real MCP stdio acceptance."""
import asyncio,base64,concurrent.futures,csv,fcntl,hashlib,json,os,pathlib,stat,subprocess as sp,sys,tempfile,threading
from unittest.mock import patch as mock_patch
import author,host_gate
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28h'))
import test as H
sys.path.pop(0)
C=H.C
sys.path.insert(0,str(ROOT/'r28k'))
from catalog import bundle,DEST as CONTROL_NAME,STAGE as CONTROL_STAGE
from verify_package import validate,verify_installed
sys.path.pop(0)
DISPATCH=ROOT/'r28l/dbes-control-run'
CONTROL=None
def dispatch(cmd,p,a=None,out=None,data=b'',code=0,want=None):
 z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; if [ -n "$3" ]; then exec 5<"$3"; fi; if [ -n "$4" ]; then exec 6<"$4"; fi; exec "$5" "$6"','dispatch',CONTROL,p,str(a or ''),str(out or ''),DISPATCH,cmd],input=data,capture_output=True,timeout=40,env=H.ENV)
 assert z.returncode==code and not z.stderr and (want is None or z.stdout==want),(cmd,z.returncode,z.stdout[:100],z.stderr)
 return z
def new(base,name):
 p=base/name;a=base/(name+'-anchor')
 for x in (p,a):x.mkdir(mode=0o700)
 for pre,profile in [('rc2',H.A),('current',C)]:
  dispatch(pre+'-stage',p,want=('STAGED '+profile.STAGE+'\n').encode())
  dispatch(pre+'-publish',p,want=('PUBLISHED '+profile.DEST+'\n').encode())
 k=H.keys(p,a);n=H.anchor(p,a,1,k)
 dispatch('transition-keyring-bootstrap',p,a,data=k+n,want=k)
 s=H.state(p,1,2);an=H.anchor(p,a,2,k,s)
 dispatch('transition-activate',p,a,data=s+an,want=s)
 return p,a,k,an,s
def setup_control(base):
 global CONTROL
 CONTROL=base/'control';CONTROL.mkdir(mode=0o700)
 raw=bundle()[0];boot=ROOT/'r28k/dbes-control-deploy'
 for cmd,data in [('stage',raw),('publish',b'')]:
  z=sp.run(['bash','-c','exec 3<"$1"; exec "$2" "$3"','bootstrap',CONTROL,boot,cmd],input=data,capture_output=True,timeout=40,env=H.ENV)
  assert z.returncode==0 and not z.stderr,(cmd,z.returncode,z.stderr)

ROWS=[]
def check(n,ok):assert ok,n;ROWS.append((n,'PASS'))
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode()
async def mcp(p,a,out,k,s):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 j=p/C.DEST;kit=j/'sdk';old=(j/'authoring/csv-profile-v1').read_bytes();new=(j/'apps/csv-profile').read_bytes();patch=(j/'authoring/forward.pzp').read_bytes()
 async with stdio_client(StdioServerParameters(command=sys.executable,args=['-B',str(R/'server.py'),'--control',str(CONTROL),'--parent',str(p),'--anchor',str(a),'--out',str(out)])) as (rd,wr):
  async with ClientSession(rd,wr) as c:
   await c.initialize();tools=await c.list_tools()
   check('exact-ten-tools',{x.name for x in tools.tools}=={f'pz_author{v}_{n}' for v in ('','_v2') for n in ('contract','build','validate','repair','save')})
   async def call(tool,args={}):
    r=await c.call_tool(tool,args);assert not r.isError,(tool,r)
    return r.structuredContent or json.loads(r.content[0].text)
   for pre,req,b,v,count in [('pz_author',kit/'requests/native-relay.pzs',(kit/'examples/native-relay').read_bytes(),1,11),('pz_author_v2',j/'authoring/csv-profile-v2.pzs',new,2,20)]:
    d=await call(pre+'_contract');check(pre+'-contract',d['version']==f'PZ-AUTHOR/{v}' and len(d['catalog_entries'])==count)
    x=await call(pre+'_build',{'request_b64':b64(req.read_bytes())});check(pre+'-build',x['ok'] and not x['executed'] and base64.b64decode(x['image_b64'])==b)
    x=await call(pre+'_validate',{'image_b64':b64(b)});check(pre+'-validate',x['ok'] and x['sha256']==sha(b))
    x=await call(pre+'_repair',{'patch_b64':b64(patch),'before_sha256':sha(old),'after_sha256':sha(new)});check(pre+'-repair',x['ok'] and base64.b64decode(x['image_b64'])==new)
    check(pre+'-no-implicit-save',not list(out.iterdir()))
    args={'image_b64':b64(b),'sha256':sha(b)};x=await call(pre+'_save',args);q=out/(sha(b)+'.elf')
    check(pre+'-save',x['ok'] and not x['executed'] and q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600)
    x=await call(pre+'_save',args);check(pre+'-duplicate-refusal',not x['ok'] and q.read_bytes()==b);q.unlink()
   # Real open session must refuse corrupt control and recover after exact restore.
   member=CONTROL/CONTROL_NAME/'README.md';raw=member.read_bytes()
   member.write_bytes(bytes([raw[0]^1])+raw[1:])
   try:
    x=await call('pz_author_v2_validate',{'image_b64':b64(new)})
    check('MCP-open-session-control-corruption-refused',not x['ok'])
   finally:member.write_bytes(raw)
   x=await call('pz_author_v2_validate',{'image_b64':b64(new)})
   check('MCP-open-session-exact-control-restore',x['ok'] and x['dispatcher_sha256']==host_gate.PIN)
   # Real MCP concurrent calls, including a no-replace publication race.
   args={'image_b64':b64(new),'sha256':sha(new)}
   results=await asyncio.gather(*(call('pz_author_v2_save',args) for _ in range(6)))
   q=out/(sha(new)+'.elf')
   check('MCP-concurrent-same-digest-one-winner',sum(bool(x['ok']) for x in results)==1 and q.read_bytes()==new and stat.S_IMODE(q.stat().st_mode)==0o600)
   check('MCP-concurrent-winner-receipt',all(x.get('authority_generation')==1 and x.get('authority_state_sha256')==sha(s) for x in results if x['ok']))
   check('MCP-concurrent-no-residue',list(out.iterdir())==[q]);q.unlink()
   H.check_tree(p,2);check('MCP-release-unchanged',True)
   s2=H.state(p,2,0);a2=H.anchor(p,a,3,k,s2);dispatch('transition-rollback',p,a,data=s2+a2,want=s2)
   for suffix,args in [('contract',{}),('build',{'request_b64':b64((j/'authoring/csv-profile-v2.pzs').read_bytes())}),('validate',{'image_b64':b64(new)}),('save',{'image_b64':b64(new),'sha256':sha(new)}),('repair',{'patch_b64':b64(patch),'before_sha256':sha(old),'after_sha256':sha(new)})]:
    x=await call('pz_author_v2_'+suffix,args);check('session-deactivation-'+suffix,not x['ok'])
   check('deactivated-no-write',not list(out.iterdir()))
def concurrency(base):
 p,a,k,an,s=new(base,'host-concurrency');j=p/C.DEST;out=base/'concurrency-out';out.mkdir(mode=0o700)
 author.configure(p,a,CONTROL)
 b=(j/'apps/csv-profile').read_bytes();old=(j/'authoring/csv-profile-v1').read_bytes();patch=(j/'authoring/forward.pzp').read_bytes();req=(j/'authoring/csv-profile-v2.pzs').read_bytes()
 b1=(j/'sdk/examples/native-relay').read_bytes()
 target_state=H.state(p,2,0);target_anchor=H.anchor(p,a,3,k,target_state)
 def transition(want=False):
  z=dispatch('transition-rollback',p,a,data=target_state+target_anchor,code=0 if want else 1)
  assert (z.returncode,z.stdout,z.stderr)==((0,target_state,b'') if want else (1,b'',b'')),(z.returncode,z.stderr)
 def all_free():
  for path in (CONTROL,CONTROL/CONTROL_NAME,p,a,j):
   fd=os.open(path,os.O_DIRECTORY)
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   finally:os.close(fd)
 def receipt(x):return x.get('ok',True) and x.get('authority_generation')==1 and x.get('authority_state_sha256')==sha(s) and x.get('authority_snapshot_sha256')==sha(s+k+an) and x.get('authority_keyring_generation')==1 and x.get('authority_anchor_sequence')==2 and x.get('control_manifest_sha256')==host_gate.MANIFEST_PIN and x.get('dispatcher_sha256')==host_gate.PIN
 before=H.snapshot(p,a)
 # Test upstream host logic between real native subcalls, not merely
 # an artificial host mutex. At each pause the native subprocess has
 # already exited; only the transaction's own three leases remain.
 for name,selector,fn,args in (
  ('contract','catalog-v2',author.contract,(2,)),
  ('build','build-v2',author.build,(b64(req),2)),
  ('validate','inspect',author.validate,(b64(b),)),
  ('repair','patch',author.repair,(b64(patch),sha(old),sha(b))),
  ('save','receive',author.save,(out,b64(b),sha(b)))):
  entered=threading.Event();resume=threading.Event();original=author.active_run
  def pause(cmd,*args,**kw):
   result=original(cmd,*args,**kw)
   if cmd==selector and threading.current_thread().name.startswith('leased-tx') and not entered.is_set():
    entered.set()
    assert resume.wait(30),'pause timeout'
   return result
  with mock_patch.object(author,'active_run',side_effect=pause):
   with concurrent.futures.ThreadPoolExecutor(max_workers=1,thread_name_prefix='leased-tx') as pool:
    job=pool.submit(author.guarded,fn,*args)
    try:
     assert entered.wait(30),name
     # No control-plane maintenance while host is between native calls.
     for lockpath in (CONTROL,CONTROL/CONTROL_NAME):
      fd=os.open(lockpath,os.O_DIRECTORY)
      try:
       try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
       except BlockingIOError:pass
       else:raise AssertionError('control lease missing')
      finally:os.close(fd)
     check('host-control-lease-between-'+name+'-subcalls',True)
     z=sp.run(['bash','-c','exec 3<"$1"; exec "$2" inspect','control',CONTROL,ROOT/'r28k/dbes-control-deploy'],capture_output=True,timeout=30,env=H.ENV)
     check('host-control-maintenance-refused-'+name,(z.returncode,z.stdout,z.stderr)==(1,b'',b''))
     transition();check('host-rollback-refused-between-'+name+'-subcalls',True)
     if name=='contract':
      k2=H.keys(p,a,2,((1,1,'A'),(2,1,'B')));an2=H.anchor(p,a,3,k2,s)
      z=dispatch('transition-keyring-update',p,a,data=k2+an2,code=1)
      check('host-keyring-update-refused-between-contract-subcalls',(z.returncode,z.stdout,z.stderr)==(1,b'',b''))
     # Another real operation must make progress while the first host
     # transaction holds shared locks.
     other=author.validate(b64(b1));check('host-concurrent-progress-'+name,receipt(other))
     if name=='save':check('host-no-final-link-before-receiver-review',not (out/(sha(b)+'.elf')).exists())
    finally:resume.set()
    result=job.result(timeout=60);check('host-transaction-receipt-'+name,receipt(result))
    if name=='save':
     q=out/(sha(b)+'.elf');check('host-final-link-after-lease-pause',q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600);q.unlink()
  all_free();check('host-locks-released-'+name,True)
 # Genuine concurrent same-digest and distinct-digest host saves.
 for tag,images,expected in [('same',[b]*8,1),('distinct',[b,b1],2)]:
  barrier=threading.Barrier(len(images))
  def save_one(image):barrier.wait(timeout=15);return author.guarded(author.save,out,b64(image),sha(image))
  with concurrent.futures.ThreadPoolExecutor(max_workers=len(images)) as pool:results=list(pool.map(save_one,images))
  check('host-save-race-'+tag,sum(bool(x['ok']) for x in results)==expected and all(receipt(x) for x in results if x['ok']))
  files=list(out.iterdir());check('host-save-race-files-'+tag,len(files)==expected and all(x.read_bytes() in images and x.name==sha(x.read_bytes())+'.elf' and stat.S_IMODE(x.stat().st_mode)==0o600 for x in files))
  for x in files:x.unlink()
  all_free()
 # Inject host failure after one actual native operation; transaction
 # wrapper must not leak leases or thread-local context.
 original=author.active_run
 def fail(cmd,*args,**kw):
  if cmd=='inspect':raise sp.TimeoutExpired('injected-host-timeout',30)
  return original(cmd,*args,**kw)
 with mock_patch.object(author,'active_run',side_effect=fail):
  result=author.guarded(author.build,b64(req),2);check('host-subcall-timeout-refused',not result['ok'])
 all_free();check('host-timeout-locks-released',author.LEASE.get() is None)
 d=author.guarded(author.build,'!',2);check('host-malformed-input-refused',not d['ok']);all_free()
 # Existing lifecycle writer holds EX; host must refuse without side effects.
 fd=os.open(a,os.O_DIRECTORY)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  d=author.guarded(author.save,out,b64(b),sha(b));check('host-writer-contention-refused',not d['ok'] and not list(out.iterdir()))
 finally:os.close(fd)
 all_free()
 # Tampered native manager copy pinned by the host transport.
 exe=base/'tampered-manager';raw=bytearray(host_gate.GATE.read_bytes());raw[-1]^=1;exe.write_bytes(raw)
 with mock_patch.object(host_gate,'GATE',exe):
  d=author.guarded(author.validate,b64(b));check('host-dispatcher-pin-refusal',not d['ok'])
 all_free()
 check('host-authority-unmodified',H.snapshot(p,a)==before)
 # Keyring rotation after leases end may preserve state bytes; receipt
 # must distinguish the new authority snapshot anyway.
 k2=H.keys(p,a,2,((1,1,'A'),(2,1,'B')));an2=H.anchor(p,a,3,k2,s);dispatch('transition-keyring-update',p,a,data=k2+an2,want=k2)
 r=author.validate(b64(b));check('host-rotation-distinct-snapshot-same-state',r['authority_state_sha256']==sha(s) and r['authority_snapshot_sha256']==sha(s+k2+an2) and r['authority_snapshot_sha256']!=sha(s+k+an) and r['authority_keyring_generation']==2 and r['authority_anchor_sequence']==3)
 target_anchor=H.anchor(p,a,4,k2,target_state)
 transition(True);check('host-deactivate-after-last-transaction',True)
 d=author.guarded(author.build,b64(req),2);check('host-new-transaction-refused-after-deactivate',not d['ok'])
 H.check_tree(p,1);H.check_tree(p,2);check('host-concurrent-trees-preserved',True)
def main(path):
 with tempfile.TemporaryDirectory(dir=ROOT,prefix='.r28j-host-') as td:
  base=pathlib.Path(td);setup_control(base);p,a,k,an,s=new(base,'host');out=base/'out';out.mkdir(mode=0o700);j=p/C.DEST;b=(j/'apps/csv-profile').read_bytes()
  def cli(*args,code=0):
   r=sp.run([sys.executable,'-BS',R/'author.py','--control',CONTROL,'--parent',p,'--anchor',a,'--version','2',*args],capture_output=True,timeout=60)
   assert r.returncode==code and not r.stderr,(r.returncode,r.stderr,r.stdout[:300]);return json.loads(r.stdout)
  d=cli('contract');check('cli-contract',len(d['catalog_entries'])==20 and d['dispatcher_sha256']==host_gate.PIN)
  oldcli=sp.run([sys.executable,'-BS',CONTROL/CONTROL_NAME/'author/author.py','--parent',p,'--anchor',a,'--version','2','contract'],capture_output=True,timeout=60)
  assert oldcli.returncode==0 and not oldcli.stderr
  legacy=json.loads(oldcli.stdout)
  check('CLI-frozen-contract-parity',all(d[key]==value for key,value in legacy.items() if key!='authority') and set(d)-set(legacy)=={'control_manifest_sha256','dispatcher_sha256'})
  d=cli('build',j/'authoring/csv-profile-v2.pzs');check('cli-build',base64.b64decode(d['image_b64'])==b and not d['executed'])
  d=cli('validate',j/'apps/csv-profile');check('cli-validate',d['ok'] and d['sha256']==sha(b))
  old=(j/'authoring/csv-profile-v1').read_bytes()
  d=cli('repair',j/'authoring/forward.pzp','--before',sha(old),'--after',sha(b));check('cli-repair',d['ok'] and d['image_b64']==b64(b))
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',out);q=out/(sha(b)+'.elf')
  check('cli-exclusive-save',d['ok'] and not d['executed'] and q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600)
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',out,code=2);check('cli-duplicate-refusal',not d['ok'] and q.read_bytes()==b);q.unlink()
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',p,code=2);check('cli-managed-output-refusal',not d['ok'])
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',a,code=2);check('cli-anchor-output-refusal',not d['ok'])
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',CONTROL,code=2);check('cli-control-output-refusal',not d['ok'])
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',CONTROL/CONTROL_NAME,code=2);check('cli-control-root-output-refusal',not d['ok'])
  before=H.snapshot(p,a);asyncio.run(mcp(p,a,out,k,s));H.check_tree(p,1);H.check_tree(p,2);check('both-trees-preserved',True)
  concurrency(base)
  files,dirs,_,_=validate(bundle()[0],__import__('hashlib').sha256(bundle()[0]).hexdigest(),host_gate.MANIFEST_PIN);verify_installed(files,dirs,CONTROL/CONTROL_NAME);check('installed-control-unchanged',True)
 assert len(set(n for n,_ in ROWS))==len(ROWS)
 with path.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','status']);w.writerows(ROWS)
 print(len(ROWS),'host case groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
