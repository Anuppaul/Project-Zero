"""Real CLI and MCP stdio through exact source admission (external harness)."""
import asyncio,base64,csv,fcntl,hashlib,json,os,pathlib,shutil,stat,subprocess as sp,sys,tempfile
import host_launch as L
R=L.R;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28h'))
import test as H
sys.path.pop(0)
sys.path.insert(0,str(ROOT/'r28n'))
import overlay_catalog as O
sys.path.pop(0)
ROWS=[]
def check(n,v):assert v,n;ROWS.append((n,'PASS'))
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode()
def boot(p,exe,cmd,data=b'',code=0,want=None):
 z=sp.run(['bash','-c','exec 3<"$1"; exec "$2" "$3"','boot',p,exe,cmd],input=data,capture_output=True,timeout=40,env=H.ENV)
 assert z.returncode==code and not z.stderr and (want is None or z.stdout==want),(cmd,z.returncode,z.stdout[:100],z.stderr)
 return z.stdout
def setup(base):
 c=base/'administrative';p=base/'managed';a=base/'anchor';out=base/'out'
 for d in (c,p,a,out):d.mkdir(mode=0o700)
 # Deliberately use shared administrative parent with distinct final roots.
 for exe,raw in [(ROOT/'r28n/dbes-host-overlay-deploy',O.bundle()[0]),(ROOT/'r28k/dbes-control-deploy',(ROOT/'r28k/dist/project-zero-dbes-control-1.1.0-lab.1-linux-x86_64.tar.gz').read_bytes())]:
  boot(c,exe,'stage',raw);boot(c,exe,'publish')
 overlay=c/O.DEST;dispatch=overlay/'r28l/dbes-control-run'
 for sel,data,want in [('rc2-stage',b'',None),('rc2-publish',b'',None),('current-stage',b'',None),('current-publish',b'',None)]:
  invoke(c,p,a,dispatch,sel,data,want)
 k=H.keys(p,a);an=H.anchor(p,a,1,k)
 invoke(c,p,a,dispatch,'transition-keyring-bootstrap',k+an,k)
 s=H.state(p,1,2);an=H.anchor(p,a,2,k,s)
 invoke(c,p,a,dispatch,'transition-activate',s+an,s)
 return c,p,a,out,overlay,k,an,s
def invoke(c,p,a,dispatcher,cmd,data,want=None,code=0):
 z=sp.run(['bash','-c','exec 3<"$1" 4<"$2" 5<"$3"; exec "$4" "$5"','dispatch',c,p,a,dispatcher,cmd],input=data,capture_output=True,timeout=40,env=H.ENV)
 assert z.returncode==code and not z.stderr and (want is None or z.stdout==want),(cmd,z.returncode,z.stdout[:100],z.stderr)
 return z.stdout
def args(c,p,a,mode='cli'):
 return ['-I','-B',str(R/'host_launch.py'),'--overlay-parent',str(c),mode,'--control',str(c),'--parent',str(p),'--anchor',str(a)]
def cli(c,p,a,*argv,code=0,site=True):
 cmd=args(c,p,a);cmd[1:1]=[] if site else ['-S']
 z=sp.run([sys.executable,*cmd,'--version','2',*map(str,argv)],capture_output=True,timeout=60)
 assert z.returncode==code and not z.stderr,(z.returncode,z.stdout[:500],z.stderr)
 return json.loads(z.stdout)
async def mcp(c,p,a,out,overlay,k,an,s):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 j=p/H.C.DEST
 b=(j/'apps/csv-profile').read_bytes();old=(j/'authoring/csv-profile-v1').read_bytes();patch=(j/'authoring/forward.pzp').read_bytes()
 async with stdio_client(StdioServerParameters(command=sys.executable,args=[*args(c,p,a,'mcp'),'--out',str(out)])) as (rd,wr):
  async with ClientSession(rd,wr) as session:
   await session.initialize();tools=await session.list_tools()
   check('MCP-exact-ten-tools',{x.name for x in tools.tools}=={f'pz_author{v}_{n}' for v in ('','_v2') for n in ('contract','build','validate','repair','save')})
   async def call(name,a={}):
    result=await session.call_tool(name,a);assert not result.isError,(name,result)
    return result.structuredContent or json.loads(result.content[0].text)
   for pre,ver,app,req,count in [('pz_author',1,(j/'sdk/examples/native-relay').read_bytes(),(j/'sdk/requests/native-relay.pzs').read_bytes(),11),('pz_author_v2',2,b,(j/'authoring/csv-profile-v2.pzs').read_bytes(),20)]:
    x=await call(pre+'_contract');check(pre+'-contract-and-receipt',len(x['catalog_entries'])==count and x['authority_snapshot_sha256']==sha(s+k+an) and x['dispatcher_sha256']==L.DISPATCHER)
    x=await call(pre+'_build',{'request_b64':b64(req)});check(pre+'-build',x['ok'] and x['image_b64']==b64(app) and not x['executed'])
    x=await call(pre+'_validate',{'image_b64':b64(app)});check(pre+'-validate',x['ok'] and x['sha256']==sha(app))
    x=await call(pre+'_repair',{'patch_b64':b64(patch),'before_sha256':sha(old),'after_sha256':sha(b)});check(pre+'-repair',x['ok'] and x['image_b64']==b64(b))
    av={'image_b64':b64(app),'sha256':sha(app)};x=await call(pre+'_save',av);q=out/(sha(app)+'.elf')
    check(pre+'-save',x['ok'] and q.read_bytes()==app and stat.S_IMODE(q.stat().st_mode)==0o600)
    x=await call(pre+'_save',av);check(pre+'-duplicate-refusal',not x['ok']);q.unlink()
   # Exclusive native maintenance is blocked while the host session holds shared locks.
   boot(c,ROOT/'r28n/dbes-host-overlay-deploy','inspect',code=1,want=b'');check('MCP-overlay-maintenance-blocked',True)
   for lockpath in (c,overlay):
    fd=os.open(lockpath,os.O_DIRECTORY)
    try:
     try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
     except BlockingIOError:pass
     else:raise AssertionError('host overlay lease missing')
    finally:os.close(fd)
   check('MCP-parent-root-leases',True)
   # Running session continues from immutable source; fresh admission refuses tampered source.
   q=overlay/'host/author.py';original=q.read_bytes();marker=out/'must-not-execute'
   q.write_text('from pathlib import Path\nPath('+repr(str(marker))+').write_text("bad")\n')
   try:
    x=await call('pz_author_v2_validate',{'image_b64':b64(b)});check('MCP-live-source-mutation-no-reimport',x['ok'] and not marker.exists())
    z=sp.run([sys.executable,*args(c,p,a),'contract'],capture_output=True,timeout=40)
    check('MCP-fresh-launch-corruption-refused',z.returncode==2 and not marker.exists() and not z.stdout)
   finally:q.write_bytes(original)
   q=overlay/'r28l/dbes-control-run';original=q.read_bytes();q.write_bytes(bytes([original[0]^1])+original[1:])
   try:
    x=await call('pz_author_v2_validate',{'image_b64':b64(b)});check('MCP-dispatcher-disk-pin-refuses',not x['ok'])
   finally:q.write_bytes(original)
   x=await call('pz_author_v2_validate',{'image_b64':b64(b)});check('MCP-restored-dispatcher',x['ok'])
   av={'image_b64':b64(b),'sha256':sha(b)}
   results=await asyncio.gather(*(call('pz_author_v2_save',av) for _ in range(6)))
   q=out/(sha(b)+'.elf');check('MCP-concurrent-save-one-winner',sum(bool(x['ok']) for x in results)==1 and q.read_bytes()==b and list(out.iterdir())==[q]);q.unlink()
   # Active payload authority can be deactivated between host operations;
   # overlay session leases do not invent an active authority lease.
   s2=H.state(p,2,0);an2=H.anchor(p,a,3,k,s2)
   invoke(c,p,a,overlay/'r28l/dbes-control-run','transition-rollback',s2+an2,s2)
   x=await call('pz_author_v2_validate',{'image_b64':b64(b)});check('MCP-active-deactivation-refusal',not x['ok'] and not list(out.iterdir()))
 boot(c,ROOT/'r28n/dbes-host-overlay-deploy','inspect',want=('OBSERVED_PUBLISHED '+O.DEST+'\n').encode());check('MCP-session-locks-released',True)
def main(output):
 with tempfile.TemporaryDirectory(prefix='.r28o-host-',dir=ROOT) as td:
  base=pathlib.Path(td);c,p,a,out,overlay,k,an,s=setup(base);j=p/H.C.DEST;b=(j/'apps/csv-profile').read_bytes();old=(j/'authoring/csv-profile-v1').read_bytes()
  x=cli(c,p,a,'contract',site=False);check('CLI-no-MCP-dependency',len(x['catalog_entries'])==20 and x['authority_snapshot_sha256']==sha(s+k+an))
  frozen=sp.run([sys.executable,'-BS',overlay/'host/author.py','--control',c,'--parent',p,'--anchor',a,'--version','2','contract'],capture_output=True,timeout=60)
  check('CLI-frozen-contract-equal',frozen.returncode==0 and not frozen.stderr and json.loads(frozen.stdout)==x)
  x=cli(c,p,a,'build',j/'authoring/csv-profile-v2.pzs');check('CLI-build-exact',x['ok'] and x['image_b64']==b64(b))
  x=cli(c,p,a,'validate',j/'apps/csv-profile');check('CLI-validate',x['ok'] and x['sha256']==sha(b))
  x=cli(c,p,a,'repair',j/'authoring/forward.pzp','--before',sha(old),'--after',sha(b));check('CLI-repair',x['ok'] and x['image_b64']==b64(b))
  for d in (overlay,overlay/'host',c,p,a):
   x=cli(c,p,a,'save',j/'apps/csv-profile','--sha256',sha(b),'--out',d,code=2);check('CLI-output-authority-refusal-'+d.name,not x['ok'])
  x=cli(c,p,a,'save',j/'apps/csv-profile','--sha256',sha(b),'--out',out)
  q=out/(sha(b)+'.elf');check('CLI-save-exact',x['ok'] and q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600)
  x=cli(c,p,a,'save',j/'apps/csv-profile','--sha256',sha(b),'--out',out,code=2);check('CLI-duplicate-refusal',not x['ok']);q.unlink()
  asyncio.run(mcp(c,p,a,out,overlay,k,an,s))
  H.check_tree(p,1);H.check_tree(p,2);check('both-payload-trees-exact',True)
  from verify_package import validate,verify_installed
  f,d,_,_=validate(O.bundle()[0],O.CHASH,O.MHASH);verify_installed(f,d,overlay);check('overlay-tree-exact-no-cache',True)
 with output.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'actual host launcher groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
