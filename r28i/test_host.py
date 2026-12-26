"""External CLI and real MCP stdio acceptance."""
import asyncio,base64,csv,hashlib,json,pathlib,stat,subprocess as sp,sys,tempfile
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
   H.check_tree(p,2);check('MCP-release-unchanged',True)
   s2=H.state(p,2,0);a2=H.anchor(p,a,3,k,s2);z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" rollback','transition',p,a,H.TRANS],input=s2+a2,capture_output=True,timeout=30,env=H.ENV);assert (z.returncode,z.stdout,z.stderr)==(0,s2,b'')
   for suffix,args in [('contract',{}),('build',{'request_b64':b64((j/'authoring/csv-profile-v2.pzs').read_bytes())}),('validate',{'image_b64':b64(new)}),('save',{'image_b64':b64(new),'sha256':sha(new)}),('repair',{'patch_b64':b64(patch),'before_sha256':sha(old),'after_sha256':sha(new)})]:
    x=await call('pz_author_v2_'+suffix,args);check('session-deactivation-'+suffix,not x['ok'])
   check('deactivated-no-write',not list(out.iterdir()))
def main(path):
 with tempfile.TemporaryDirectory(dir=ROOT,prefix='.r28i-host-') as td:
  base=pathlib.Path(td);p,a,k,an,s=new(base,'host');out=base/'out';out.mkdir(mode=0o700);j=p/C.DEST;b=(j/'apps/csv-profile').read_bytes()
  def cli(*args,code=0):
   r=sp.run([sys.executable,'-BS',R/'author.py','--parent',p,'--anchor',a,'--version','2',*args],capture_output=True,timeout=60)
   assert r.returncode==code and not r.stderr,(r.returncode,r.stderr,r.stdout[:300]);return json.loads(r.stdout)
  d=cli('contract');check('cli-contract',len(d['catalog_entries'])==20)
  d=cli('build',j/'authoring/csv-profile-v2.pzs');check('cli-build',base64.b64decode(d['image_b64'])==b and not d['executed'])
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',p,code=2);check('cli-managed-output-refusal',not d['ok'])
  d=cli('save',j/'apps/csv-profile','--sha256',sha(b),'--out',a,code=2);check('cli-anchor-output-refusal',not d['ok'])
  before=H.snapshot(p,a);asyncio.run(mcp(p,a,out,k,s));H.check_tree(p,1);H.check_tree(p,2);check('both-trees-preserved',True)
 with path.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','status']);w.writerows(ROWS)
 print(len(ROWS),'host case groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
