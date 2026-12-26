"""External verification only. Never executes candidates through the adapter."""
import argparse,asyncio,base64,csv,hashlib,importlib.metadata,json,os,shutil,signal,stat,struct,subprocess,sys,tempfile,time
from pathlib import Path
import author,host_gate
R=Path(__file__).resolve().parent
rows=[]
def check(name,condition):
 if not condition:raise AssertionError(name)
 rows.append((name,'PASS'))
def ok(result):return result.get('ok') is True and result['executed'] is False
def refusal(result):return result.get('ok') is False and result['executed'] is False
def b64(b):return author.b64(b)
def sha(b):return author.sha(b)
def change_catalog(w,cat):
 n=struct.unpack_from('<I',w,12)[0]
 return w[:12]+struct.pack('<I',len(cat))+w[16:40]+cat+w[40+n:]
def mutate_caller(w,old,new):
 n,cs,rs=struct.unpack_from('<3I',w,12)
 off=40+n+56*cs+24*rs
 lit=w[off:];assert lit.count(old)==1
 lit=lit.replace(old,new)
 # Independent fixture authoring: explicit byte edit and descriptor digest.
 d=40+n+24
 return w[:d]+hashlib.sha256(lit).digest()+w[d+32:off]+lit
def patch(a,b):
 diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y];assert len(a)==len(b) and diff
 start,end=diff[0],diff[-1]+1
 return b'PZPAT01\0'+struct.pack('<4I',len(a),len(b),1,0)+hashlib.sha256(a).digest()+hashlib.sha256(b).digest()+struct.pack('<4I',start,end-start,end-start,0)+a+b[start:end]
def run_reviewed(root,name,body,input):
 # Only locally known, explicitly reviewed fixture is run by independent test harness.
 p=root/name;p.write_bytes(body);p.chmod(0o700)
 return subprocess.run([p],input=input,capture_output=True,timeout=5,env={})
def main(kit,output,report):
 author.configure(kit);c1=author.contract(1);c2=author.contract(2)
 for v,c,ids in [(1,c1,[*range(1,6),*range(100,106)]),(2,c2,[*range(1,6),*range(100,115)])]:
  cat=base64.b64decode(c['catalog_b64']);check(f'v{v} catalog identity',sha(cat)==c['catalog_sha256'])
  check(f'v{v} IDs',[e['id'] for e in c['catalog_entries']]==ids)
  pos=24+56*len(ids)
  for e in c['catalog_entries']:
   n=e['file_size'];check(f'v{v} component {e["id"]}',sha(cat[pos:pos+n])==e['sha256'] and e['memory_size']==n);pos+=n
  check(f'v{v} complete catalog',pos==len(cat));check(f'v{v} complete ABI docs',len(c['abi_documents'])==(4 if v==1 else 8))
 check('v1 descriptor compatibility',c1['catalog_entries']==c2['catalog_entries'][:11])
 check('unknown version',refusal(author.guarded(author.contract,3)))
 cat2=base64.b64decode(c2['catalog_b64'])
 for f in sorted((kit/'requests').glob('*.pzs')):
  w=f.read_bytes();expected=(kit/'examples'/f.stem).read_bytes();n=struct.unpack_from('<I',w,12)[0];pin=sha(w[40:40+n])
  # Exact historical selector requests are never silently translated.
  for v,c in [(1,c1),(2,c2)]:
   res=author.guarded(author.build,b64(w),v)
   if pin==c['catalog_sha256']:check(f'{f.stem} exact v{v}',ok(res) and base64.b64decode(res['image_b64'])==expected)
   else:check(f'{f.stem} foreign v{v} refused',refusal(res))
  # Explicit external reauthoring against canonical catalog, never automatic.
  res=author.guarded(author.build,b64(change_catalog(w,cat2)),2)
  if f.stem=='add64':check('add64 conflicting ID rejected',refusal(res))
  else:check(f'{f.stem} explicit v2 canonical build',ok(res) and base64.b64decode(res['image_b64'])==expected)
 # Replay original R27-A artifacts, not regenerated approximations.
 fixtures=R.parent/'r27a/fixtures'
 a,b=[(fixtures/f'v{i}.elf').read_bytes() for i in (1,2)]
 for i,expected in [(1,a),(2,b)]:
  wire=(fixtures/f'v{i}.pzs').read_bytes()
  res=author.build(b64(wire),1);check(f'R27-A v{i} byte-exact v1 build',base64.b64decode(res['image_b64'])==expected)
  res=author.build(b64(change_catalog(wire,cat2)),2);check(f'R27-A v{i} explicit v2 reauthor',base64.b64decode(res['image_b64'])==expected)
 for name,x,y in [('forward',a,b),('reverse',b,a)]:
  res=author.repair(b64((fixtures/(name+'.pzp')).read_bytes()),sha(x),sha(y))
  check('R27-A '+name+' original patch',base64.b64decode(res['image_b64'])==y)
 w=(kit/'requests/text-fingerprint.pzs').read_bytes();good=author.build(b64(w),2);new=base64.b64decode(good['image_b64'])
 defective=mutate_caller(w,bytes.fromhex('4c896c2418'),bytes.fromhex('4889442418'))
 bad=author.build(b64(defective),2);old=base64.b64decode(bad['image_b64'])
 # Entry UD2 would fault if the authoring adapter executed the candidate.
 n,cs,rs=struct.unpack_from('<3I',w,12);off=40+n+56*cs+24*rs;d=40+n+24
 lit=b'\x0f\x0b'+w[off+2:];fault=w[:d]+hashlib.sha256(lit).digest()+w[d+32:off]+lit
 res=author.build(b64(fault),2)
 check('faulting candidate is structural-only',ok(res) and base64.b64decode(res['image_b64'])[288:290]==b'\x0f\x0b' and not res['saved'])
 check('explicit distinct reviewed byte variants',old!=new)
 data='Aé বাংলা 🌍'.encode();expected=struct.pack('<QQ',len(data),len(data.decode()))+hashlib.sha256(data).digest()
 with tempfile.TemporaryDirectory(dir=output) as td:
  tmp=Path(td);x=run_reviewed(tmp,'before',old,data);y=run_reviewed(tmp,'after',new,data)
  check('independent reproduction of byte-count defect',x.returncode==0 and x.stdout==struct.pack('<Q',len(data.decode()))+expected[8:])
  check('independent corrected behavior',y.returncode==0 and y.stdout==expected)
 p=patch(old,new)
 for a,b,wire,label in [(old,new,p,'forward'),(new,old,patch(new,old),'reverse')]:
  res=author.repair(b64(wire),sha(a),sha(b));check(label+' exact native repair',ok(res) and base64.b64decode(res['image_b64'])==b)
 check('wrong independent digest refuses',refusal(author.guarded(author.repair,b64(p),'0'*64,sha(new))))
 check('trailing patch refuses',refusal(author.guarded(author.repair,b64(p+b'x'),sha(old),sha(new))))
 check('malformed base64',refusal(author.guarded(author.validate,'YQ')))
 check('malformed ELF',refusal(author.guarded(author.validate,b64(b'no ELF'))))
 check('structural validation',ok(author.validate(b64(new))))
 check('no implicit files',not list(output.iterdir()))
 check('wrong save digest',refusal(author.guarded(author.save,output,b64(new),'0'*64)))
 s=author.save(output,b64(new),sha(new));dest=Path(s['path'])
 check('exclusive data-only save',ok(s) and s['saved'] and dest.read_bytes()==new and stat.S_IMODE(dest.stat().st_mode)==0o600)
 check('duplicate refuses',refusal(author.guarded(author.save,output,b64(new),sha(new))))
 dest.unlink();dest.symlink_to('/dev/null')
 check('symlink destination refuses',refusal(author.guarded(author.save,output,b64(new),sha(new))) and dest.is_symlink());dest.unlink()
 with tempfile.TemporaryDirectory(dir=output) as td:
  copy=Path(td)/'kit';shutil.copytree(kit,copy);author.configure(copy)
  for rel,fn in [('bin/pz-sdk',lambda:author.guarded(author.build,b64(w),2)),('bin/pz-core',lambda:author.guarded(author.validate,b64(new))),('catalogs/catalog.pzc',lambda:author.guarded(author.contract,2)),('abi/r26f.md',lambda:author.guarded(author.contract,2))]:
   f=copy/rel;original=f.read_bytes();f.write_bytes(bytes([original[0]^1])+original[1:]);check(rel+' tamper refused',refusal(fn()));f.write_bytes(original)
   f.rename(f.with_suffix('.original'));f.symlink_to(f.with_suffix('.original'));check(rel+' symlink refused',refusal(fn()));f.unlink();f.with_suffix('.original').rename(f)
  f=copy/'bin/pz-sdk';f.chmod(0o700);check('tool mode refused',refusal(author.guarded(author.build,b64(w),2)));f.chmod(0o755)
  l=copy/'bin/alias';os.link(f,l);check('tool hardlink refused',refusal(author.guarded(author.build,b64(w),2)));l.unlink()
  copy.chmod(0o755)
  try:author.configure(copy)
  except host_gate.GateError:check('nonprivate kit refused',True)
  else:check('nonprivate kit refused',False)
 author.configure(kit)
 # Check sealed host gateway image hash independently and reject tampering.
 gate=host_gate.GATE
 with tempfile.TemporaryDirectory(dir=output) as td:
  fake=Path(td)/'gate';b=gate.read_bytes();fake.write_bytes(b[:-1]+bytes([b[-1]^1]));host_gate.GATE=fake
  try:check('gateway byte tamper refused',refusal(author.guarded(author.build,b64(w),2)))
  finally:host_gate.GATE=gate
 # Native probes pause at the exact pre-read and post-seal boundaries.
 from layout import layout
 for stage in ('before-read','after-seal'):
  with tempfile.TemporaryDirectory(dir=output) as td:
   t=Path(td);copy=t/'kit';shutil.copytree(kit,copy);probe=t/'probe';probe.write_bytes(layout(stage));probe.chmod(0o700)
   f=copy/'bin/pz-sdk';original=f.read_bytes();fd=host_gate.directory(copy)
   try:
    with (t/'request').open('w+b') as request:
     request.write(w);request.seek(0)
     proc=subprocess.Popen([probe,'build-v2',str(fd)],stdin=request,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={},pass_fds=(fd,))
     try:
      deadline=time.monotonic()+5
      while True:
       pid,status=os.waitpid(proc.pid,os.WUNTRACED|os.WNOHANG)
       if pid:break
       if time.monotonic()>deadline:raise AssertionError('native probe timeout')
       time.sleep(.01)
      check(stage+' native pause',os.WIFSTOPPED(status))
      f.write_bytes(bytes([original[0]^1])+original[1:])
      os.kill(proc.pid,signal.SIGCONT);stdout,stderr=proc.communicate(timeout=5)
      check(stage+' mutation gate',not stdout and proc.returncode!=0 if stage=='before-read' else proc.returncode==0 and stdout==new and not stderr)
     finally:
      if proc.poll() is None:proc.kill();proc.wait()
   finally:os.close(fd)
 check('wrong native selector denied',host_gate.run(kit,'build',w).returncode!=0)
 check('literal gateway rebuild',subprocess.check_output([sys.executable,R/'layout.py',output/'gate-rebuilt']).decode().split()[1]==host_gate.PIN and (output/'gate-rebuilt').read_bytes()==gate.read_bytes());(output/'gate-rebuilt').unlink()
 check('actual CLI build',json.loads(subprocess.check_output([sys.executable,R/'author.py','--kit',kit,'--version','2','build',kit/'requests/text-fingerprint.pzs']))['sha256']==sha(new))
 asyncio.run(mcp_test(kit,output,w,new,p,old))
 with report.open('w') as f:
  writer=csv.writer(f);writer.writerow(['case','status']);writer.writerows(rows)
 print(f'{len(rows)} case groups PASS; MCP {importlib.metadata.version("mcp")}; native gateway {host_gate.PIN}')
async def mcp_test(kit,out,w,new,p,old):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 async with stdio_client(StdioServerParameters(command=sys.executable,args=[str(R/'server.py'),'--kit',str(kit),'--out',str(out)])) as (rd,wr):
  async with ClientSession(rd,wr) as client:
   await client.initialize()
   tools=await client.list_tools();names={t.name for t in tools.tools}
   check('real MCP ten tools',names=={f'pz_author{v}_{n}' for v in ('','_v2') for n in ('contract','build','validate','repair','save')})
   async def call(n,args={}):
    result=await client.call_tool(n,args);assert not result.isError,result
    return result.structuredContent or json.loads(result.content[0].text)
   for v,prefix in [(1,'pz_author'),(2,'pz_author_v2')]:
    c=await call(prefix+'_contract');check(f'MCP v{v} contract',c['version']==f'PZ-AUTHOR/{v}')
    wire=(kit/'requests/native-relay.pzs').read_bytes() if v==1 else w
    built=await call(prefix+'_build',{'request_b64':b64(wire)});check(f'MCP v{v} build',ok(built))
    val=await call(prefix+'_validate',{'image_b64':built['image_b64']});check(f'MCP v{v} validate',ok(val))
    fixed=await call(prefix+'_repair',{'patch_b64':b64(p),'before_sha256':sha(old),'after_sha256':sha(new)});check(f'MCP v{v} repair',ok(fixed) and fixed['sha256']==sha(new))
    check(f'MCP v{v} pre-save no files',not list(out.iterdir()))
    saved=await call(prefix+'_save',{'image_b64':built['image_b64'],'sha256':built['sha256']});check(f'MCP v{v} save',ok(saved) and Path(saved['path']).read_bytes()==base64.b64decode(built['image_b64']));Path(saved['path']).unlink()
   check('MCP cross-version refusal',refusal(await call('pz_author_build',{'request_b64':b64(w)})))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--kit',type=Path,required=True);p.add_argument('--report',type=Path,default=R/'cases.csv');a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='r27b-test-',dir=R.parent) as td:main(a.kit.resolve(),Path(td),a.report)
