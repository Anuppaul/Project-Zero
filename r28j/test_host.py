"""External CLI and real MCP stdio acceptance."""
import asyncio,base64,concurrent.futures,csv,fcntl,hashlib,json,os,pathlib,stat,subprocess as sp,sys,tempfile,threading
from unittest.mock import patch as mock_patch
import author,host_gate
from test_native import H,C,new,ROOT,R
ROWS=[]
def check(n,ok):assert ok,n;ROWS.append((n,'PASS'))
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode()
async def mcp(p,a,out,k,s):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 j=p/C.DEST;kit=j/'sdk';old=(j/'authoring/csv-profile-v1').read_bytes();new=(j/'apps/csv-profile').read_bytes();patch=(j/'authoring/forward.pzp').read_bytes()
 async with stdio_client(StdioServerParameters(command=sys.executable,args=['-B',str(R/'server.py'),'--parent',str(p),'--anchor',str(a),'--out',str(out)])) as (rd,wr):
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
   # Real MCP concurrent calls, including a no-replace publication race.
   args={'image_b64':b64(new),'sha256':sha(new)}
   results=await asyncio.gather(*(call('pz_author_v2_save',args) for _ in range(6)))
   q=out/(sha(new)+'.elf')
   check('MCP-concurrent-same-digest-one-winner',sum(bool(x['ok']) for x in results)==1 and q.read_bytes()==new and stat.S_IMODE(q.stat().st_mode)==0o600)
   check('MCP-concurrent-winner-receipt',all(x.get('authority_generation')==1 and x.get('authority_state_sha256')==sha(s) for x in results if x['ok']))
   check('MCP-concurrent-no-residue',list(out.iterdir())==[q]);q.unlink()
   H.check_tree(p,2);check('MCP-release-unchanged',True)
   s2=H.state(p,2,0);a2=H.anchor(p,a,3,k,s2);z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" rollback','transition',p,a,H.TRANS],input=s2+a2,capture_output=True,timeout=30,env=H.ENV);assert (z.returncode,z.stdout,z.stderr)==(0,s2,b'')
   for suffix,args in [('contract',{}),('build',{'request_b64':b64((j/'authoring/csv-profile-v2.pzs').read_bytes())}),('validate',{'image_b64':b64(new)}),('save',{'image_b64':b64(new),'sha256':sha(new)}),('repair',{'patch_b64':b64(patch),'before_sha256':sha(old),'after_sha256':sha(new)})]:
    x=await call('pz_author_v2_'+suffix,args);check('session-deactivation-'+suffix,not x['ok'])
   check('deactivated-no-write',not list(out.iterdir()))
def concurrency(base):
 p,a,k,an,s=new(base,'host-concurrency');j=p/C.DEST;out=base/'concurrency-out';out.mkdir(mode=0o700)
 author.configure(p,a)
 b=(j/'apps/csv-profile').read_bytes();old=(j/'authoring/csv-profile-v1').read_bytes();patch=(j/'authoring/forward.pzp').read_bytes();req=(j/'authoring/csv-profile-v2.pzs').read_bytes()
 b1=(j/'sdk/examples/native-relay').read_bytes()
 target_state=H.state(p,2,0);target_anchor=H.anchor(p,a,3,k,target_state)
 def transition(want=False):
  z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" rollback','transition',p,a,H.TRANS],input=target_state+target_anchor,capture_output=True,timeout=30,env=H.ENV)
  assert (z.returncode,z.stdout,z.stderr)==((0,target_state,b'') if want else (1,b'',b'')),(z.returncode,z.stderr)
 def all_free():
  for path in (p,a,j):
   fd=os.open(path,os.O_DIRECTORY)
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   finally:os.close(fd)
 def receipt(x):return x.get('ok',True) and x.get('authority_generation')==1 and x.get('authority_state_sha256')==sha(s) and x.get('authority_snapshot_sha256')==sha(s+k+an) and x.get('authority_keyring_generation')==1 and x.get('authority_anchor_sequence')==2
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
     transition();check('host-rollback-refused-between-'+name+'-subcalls',True)
     if name=='contract':
      k2=H.keys(p,a,2,((1,1,'A'),(2,1,'B')));an2=H.anchor(p,a,3,k2,s)
      z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" keyring-update','transition',p,a,H.TRANS],input=k2+an2,capture_output=True,timeout=30,env=H.ENV)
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
  d=author.guarded(author.validate,b64(b));check('host-manager-pin-refusal',not d['ok'])
 all_free()
 check('host-authority-unmodified',H.snapshot(p,a)==before)
 # Keyring rotation after leases end may preserve state bytes; receipt
 # must distinguish the new authority snapshot anyway.
 k2=H.keys(p,a,2,((1,1,'A'),(2,1,'B')));an2=H.anchor(p,a,3,k2,s);H.update(p,a,k2,an2)
 r=author.validate(b64(b));check('host-rotation-distinct-snapshot-same-state',r['authority_state_sha256']==sha(s) and r['authority_snapshot_sha256']==sha(s+k2+an2) and r['authority_snapshot_sha256']!=sha(s+k+an) and r['authority_keyring_generation']==2 and r['authority_anchor_sequence']==3)
 target_anchor=H.anchor(p,a,4,k2,target_state)
 transition(True);check('host-deactivate-after-last-transaction',True)
 d=author.guarded(author.build,b64(req),2);check('host-new-transaction-refused-after-deactivate',not d['ok'])
 H.check_tree(p,1);H.check_tree(p,2);check('host-concurrent-trees-preserved',True)
def main(path):
 with tempfile.TemporaryDirectory(dir=ROOT,prefix='.r28j-host-') as td:
  base=pathlib.Path(td);p,a,k,an,s=new(base,'host');out=base/'out';out.mkdir(mode=0o700);j=p/C.DEST;b=(j/'apps/csv-profile').read_bytes()
  def cli(*args,code=0):
   r=sp.run([sys.executable,'-BS',R/'author.py','--parent',p,'--anchor',a,'--version','2',*args],capture_output=True,timeout=60)
   assert r.returncode==code and not r.stderr,(r.returncode,r.stderr,r.stdout[:300]);return json.loads(r.stdout)
  d=cli('contract');check('cli-contract',len(d['catalog_entries'])==20)
  d=cli('build',j/'authoring/csv-profile-v2.pzs');check('cli-build',base64.b64decode(d['image_b64'])==b and not d['executed'])
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',p,code=2);check('cli-managed-output-refusal',not d['ok'])
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',a,code=2);check('cli-anchor-output-refusal',not d['ok'])
  before=H.snapshot(p,a);asyncio.run(mcp(p,a,out,k,s));H.check_tree(p,1);H.check_tree(p,2);check('both-trees-preserved',True)
  concurrency(base)
 assert len(set(n for n,_ in ROWS))==len(ROWS)
 with path.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','status']);w.writerows(ROWS)
 print(len(ROWS),'host case groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
