"""Actual Codex CLI registration and app-server RPC acceptance.
No model turn is started. No auth/config from the user's home is read.
If the read-only sandbox is unavailable, report BLOCKED; never bypass it.
"""
if not __debug__:raise RuntimeError("Do not run acceptance tools with Python optimization enabled.")
from pathlib import Path
import argparse,base64,hashlib,json,os,queue,shutil,subprocess,sys,threading,time
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28r'))
NAME='project_zero_r28r'
EXPECTED={f'pz_author{v}_{n}' for v in ('','_v2') for n in ('contract','build','validate','repair','save')}
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode('ascii')

class RPC:
 def __init__(self,cmd,env,base):
  self.q=queue.Queue();self.i=0;self.stderr=(base/'stderr-private.log').open('w')
  self.p=subprocess.Popen(cmd,env=env,cwd=base,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.stderr,text=True,encoding='utf-8')
  def read():
   try:
    for line in self.p.stdout:self.q.put(json.loads(line))
   except Exception as e:self.q.put(e)
   finally:self.q.put(None)
  self.reader=threading.Thread(target=read,daemon=True);self.reader.start()
 def send(self,method,params=None,notification=False):
  self.i+=1;data={'jsonrpc':'2.0','method':method}
  if params is not None:data['params']=params
  if not notification:data['id']=self.i
  self.p.stdin.write(json.dumps(data)+'\n');self.p.stdin.flush()
  if notification:return
  end=time.monotonic()+60
  while True:
   item=self.q.get(timeout=max(0.01,end-time.monotonic()))
   if item is None:raise RuntimeError('Codex app-server exited')
   if isinstance(item,Exception):raise item
   if item.get('id')==self.i:return item
   if 'id' in item:raise RuntimeError('unexpected server request; no automatic approval')
   if time.monotonic()>=end:raise TimeoutError(method)
 def result(self,method,params=None):
  r=self.send(method,params)
  if 'error' in r:raise RuntimeError(method+' failed: '+str(r['error'].get('code')))
  return r['result']
 def close(self):
  self.p.stdin.close()
  try:self.p.wait(timeout=5)
  except subprocess.TimeoutExpired:
   self.p.terminate()
   try:self.p.wait(timeout=5)
   except subprocess.TimeoutExpired:self.p.kill();self.p.wait()
  self.reader.join(timeout=5);self.p.stdout.close();self.stderr.close()

def test(fixture,base,codex,require):
 from lab_setup import launcher,dirs,ACTIVE,exact
 c,p,a,_=dirs(fixture);kit=p/ACTIVE/'sdk';authority=json.loads((fixture/'context.json').read_text())['authority_snapshot_sha256']
 base.mkdir(mode=0o700);home=base/'codex-home';home.mkdir(mode=0o700)
 out=base/'reviewed';out.mkdir(mode=0o700)
 env={k:os.environ[k] for k in ('PATH','LANG','LC_ALL','LD_LIBRARY_PATH','SSL_CERT_FILE') if k in os.environ}
 env.update(CODEX_HOME=str(home),HOME=str(home),CODEX_NO_UPDATE='1',PYTHONDONTWRITEBYTECODE='1')
 checks=[]
 def check(name,condition):
  if not condition:raise AssertionError(name)
  checks.append(dict(case=name,status='PASS'))
 def run(*args):
  return subprocess.run([codex,*args],env=env,cwd=base,check=True,capture_output=True,text=True,timeout=60).stdout
 version=run('--version').strip()
 argv=launcher(fixture,out)
 run('mcp','add',NAME,'--',sys.executable,*argv)
 listed=json.loads(run('mcp','list','--json'))
 check('isolated Codex CLI MCP registration',len(listed)==1 and listed[0]['name']==NAME and listed[0]['enabled'] and listed[0]['transport']['type']=='stdio' and listed[0]['transport']['args']==argv)
 rpc=RPC([codex,'app-server','--listen','stdio://'],env,base)
 blocked=None
 try:
  init=rpc.result('initialize',{'clientInfo':{'name':'project-zero-r28r-acceptance','version':'1.0'},'capabilities':{'experimentalApi':True}})
  check('actual Codex app-server initialize',init['platformOs']=='linux' and Path(init['codexHome'])==home)
  rpc.send('initialized',notification=True)
  status=rpc.result('mcpServerStatus/list',{'serverName':NAME})
  check('actual Codex discovers single server',len(status['data'])==1 and status['data'][0]['name']==NAME)
  s=status['data'][0];tools=s['tools']
  check('actual Codex discovers ten tools',set(tools)==EXPECTED and s['serverInfo']['name']=='Project Zero versioned native authoring')
  fields={'contract':set(),'build':{'request_b64'},'validate':{'image_b64'},'repair':{'patch_b64','before_sha256','after_sha256'},'save':{'image_b64','sha256'}}
  for name,t in sorted(tools.items()):
   op=name.rsplit('_',1)[1];schema=t['inputSchema'];annotation=t['annotations']
   check('Codex schema '+name,set(schema['properties'])==fields[op] and set(schema.get('required',[]))==fields[op] and annotation['readOnlyHint']==(op!='save') and annotation['openWorldHint'] is False)
  check('Codex discovery creates no candidate',not list(out.iterdir()))
  tr=rpc.send('thread/start',{'cwd':str(base),'ephemeral':True,'approvalPolicy':'never','sandbox':'read-only'})
  if 'error' in tr:
   msg=tr['error'].get('message','')
   if 'bwrap:' in msg and ('Operation not permitted' in msg or 'Permission denied' in msg):
    blocked='Read-only Codex thread creation blocked by bubblewrap/namespace permissions; no sandbox fallback.'
   else:raise RuntimeError('Unexpected Codex thread/start failure: '+str(tr['error'].get('code')))
  else:
   tid=tr['result']['thread']['id']
   check('actual read-only Codex thread created',bool(tid))
   def call(tool,args):
    r=rpc.result('mcpServer/tool/call',{'threadId':tid,'server':NAME,'tool':tool,'arguments':args})
    if r.get('isError'):raise AssertionError(tool+' MCP error')
    j=json.loads(next(x['text'] for x in r['content'] if x['type']=='text'))
    if r.get('structuredContent') is not None:assert r['structuredContent']==j
    return j
   def ok(r):return r.get('ok') is True and r.get('executed') is False
   def deny(r):return r.get('ok') is False and r.get('executed') is False
   old=(p/ACTIVE/'authoring/csv-profile-v1').read_bytes();new=(p/ACTIVE/'apps/csv-profile').read_bytes()
   patch=(p/ACTIVE/'authoring/forward.pzp').read_bytes()
   for version_num,pre,catname,example in [(1,'pz_author','r26b.pzc','native-relay'),(2,'pz_author_v2','catalog.pzc','text-fingerprint')]:
    cat=(kit/'catalogs'/catname).read_bytes();wire=(kit/'requests'/(example+'.pzs')).read_bytes();exe=(kit/'examples'/example).read_bytes()
    c=call(pre+'_contract',{});check(pre+' real Codex contract',c['version']==f'PZ-AUTHOR/{version_num}' and base64.b64decode(c['catalog_b64'])==cat and c['catalog_sha256']==sha(cat) and '/'+catname+';' in c['catalog'] and c['authority_snapshot_sha256']==authority and c['dispatcher_sha256']=='972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749')
    b=call(pre+'_build',{'request_b64':b64(wire)});check(pre+' real Codex build',ok(b) and not b['saved'] and base64.b64decode(b['image_b64'])==exe and b['sha256']==sha(exe))
    val=call(pre+'_validate',{'image_b64':b['image_b64']});check(pre+' real Codex validate',ok(val) and val['sha256']==sha(exe))
    rep=call(pre+'_repair',{'patch_b64':b64(patch),'before_sha256':sha(old),'after_sha256':sha(new)});check(pre+' real Codex repair',ok(rep) and base64.b64decode(rep['image_b64'])==new)
    check(pre+' real Codex no implicit save',not list(out.iterdir()))
    saved=call(pre+'_save',{'image_b64':b['image_b64'],'sha256':b['sha256']})
    f=out/(sha(exe)+'.elf');check(pre+' real Codex explicit save',ok(saved) and saved['saved'] and Path(saved['path'])==f and f.read_bytes()==exe and f.stat().st_mode&0o777==0o600)
    duplicate=call(pre+'_save',{'image_b64':b['image_b64'],'sha256':b['sha256']});check(pre+' real Codex duplicate refusal',deny(duplicate));f.unlink()
   check('real Codex foreign catalog refusal',deny(call('pz_author_build',{'request_b64':b64((kit/'requests/text-fingerprint.pzs').read_bytes())})))
 finally:rpc.close()
 run('mcp','remove',NAME)
 check('isolated Codex config removal',json.loads(run('mcp','list','--json'))==[])
 exact(fixture)
 return dict(client=version,credential_scope='fresh private CODEX_HOME; no model turns',thread_acceptance='BLOCKED' if blocked else 'PASS',blocker=blocked,results=checks)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--codex',default='codex');p.add_argument('--require-thread',action='store_true');a=p.parse_args()
 executable=shutil.which(a.codex)
 if not executable:raise SystemExit('Codex CLI missing')
 evidence=test(a.fixture.resolve(),a.work.resolve(),executable,a.require_thread)
 a.report.write_text(json.dumps(evidence,indent=2)+'\n')
 print(f"{len(evidence['results'])} Codex groups PASS; thread acceptance {evidence['thread_acceptance']}")
 sys.exit(3 if a.require_thread and evidence['thread_acceptance']!='PASS' else 0)
