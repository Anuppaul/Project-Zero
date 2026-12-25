"""Actual MCP SDK stdio, direct CLI and isolated reviewed native artifact tests."""
import asyncio,csv,hashlib,importlib.util,json,os,random,stat,struct,subprocess as sp,sys,tempfile
from pathlib import Path
from layout import evidence,patch,R
from author import sha,b64,CATALOG_PIN,MAX
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
spec=importlib.util.spec_from_file_location('legacy_client',R.parent/'r24b/client.py');legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
def flip(b,i):
 b=bytearray(b);b[i]^=1;return bytes(b)
def change(b,i,v):
 b=bytearray(b);struct.pack_into('<I',b,i,v);return bytes(b)
def main(out):
 rows=[]
 def ok(label,kind):rows.append((label,kind,'PASS'))
 fs=evidence()
 for n,b in fs.items():assert (R/'fixtures'/n).read_bytes()==b;ok('literal evidence '+n,'independent explicit layout')
 old,new=fs['v1.elf'],fs['v2.elf'];h1,h2=sha(old),sha(new)
 assert old!=new and len(old)==len(new)
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);root=t/'mcp';cli=t/'cli';root.mkdir(mode=0o700);cli.mkdir(mode=0o700)
  async def mcp():
   params=StdioServerParameters(command=sys.executable,args=[str(R/'server.py'),'--out',str(root)])
   async with stdio_client(params) as (read,write):
    async with ClientSession(read,write) as s:
     init=await s.initialize();assert init.serverInfo.name=='Project Zero native authoring';ok('actual MCP SDK stdio initialize','MCP SDK 1.29.0')
     tools={i.name:i for i in (await s.list_tools()).tools}
     assert set(tools)=={'pz_contract','pz_validate','pz_save','pz_author_contract','pz_author_build','pz_author_validate','pz_author_repair','pz_author_save'}
     assert tools['pz_author_save'].annotations.readOnlyHint is False and all(tools[n].annotations.readOnlyHint for n in tools if n not in ('pz_author_save','pz_save'))
     ok('legacy plus model-neutral tool discovery and annotations','MCP SDK')
     async def call(name,args={}):return legacy.result(await s.call_tool('pz_author_'+name,args))
     async def good(label,name,args,want):
      d=await call(name,args);assert d['ok'] and not d['executed'] and d['inspection']['status']==0 and d['sha256']==sha(want) and d['size']==len(want),d
      if name!='save':assert not d['saved'] and d['image_b64']==b64(want)
      ok(label,'actual MCP SDK/native');return d
     async def bad(label,name,args,phase,status=None):
      d=await call(name,args);assert not d['ok'] and not d['executed'] and d['phase']==phase and d['native_exit']==status and 'image_b64' not in d and 'path' not in d,(label,d)
      ok(label,'actual MCP SDK/native refusal');return d
     d=await call('contract');assert d['version']=='PZ-AUTHOR/1' and d['catalog_sha256']==CATALOG_PIN;ok('fixed independent catalog pin in model-neutral contract','actual MCP SDK')
     cat=(R.parent/'r26b/fixtures/services.pzc').read_bytes();assert d['catalog_b64']==b64(cat) and len(d['catalog_entries'])==11
     for i,e in enumerate(d['catalog_entries']):
      offset=24+56*i;assert (e['id'],e['abi_version'],e['file_size'],e['alignment'],e['section_class'])==struct.unpack_from('<5I',cat,offset) and e['sha256']==cat[offset+24:offset+56].hex()
     assert set(d['sdk_wire'])=={'header','body','component','relocation','layout','exit'} and 'patch_wire' in d
     ok('remote-style client obtains exact catalog and complete wire metadata without repo read','actual MCP SDK')
     legacy_contract=legacy.result(await s.call_tool('pz_contract'));assert legacy_contract['receiver']=='R24-A native pz-decode';ok('unchanged legacy contract','MCP SDK')
     m=dict(version='PZ-BGF/1',target='linux-x86_64-elf',size=len(old),records=['h'+old.hex()])
     d=legacy.result(await s.call_tool('pz_validate',{'manifest':m}));assert d['sha256']==h1 and not d['executed'];ok('unchanged legacy validate','MCP SDK')
     draft=await good('author v1 with native SDK','build',{'request_b64':b64(fs['v1.pzs'])},old)
     # Separate harness authorization of reviewed exact image; observe actual defect before repair.
     observed=t/'observed';observed.mkdir();f=observed/'draft';f.write_bytes(old);f.chmod(0o700)
     body=b'A\nB\nC\r';p0=sp.run(['unshare','-Urnpf','--kill-child','chroot',observed,'/draft'],input=body,capture_output=True,timeout=15)
     assert (p0.returncode,p0.stdout,p0.stderr)==(0,struct.pack('<QQ',len(body),1),b'') and body.count(b'\n')==2
     ok('draft behavior defect observed before requesting repair','isolated reviewed native fixture')
     await good('strict validate v1','validate',{'image_b64':b64(old)},old)
     req=fs['v1.pzs'];desc=40+struct.unpack_from('<I',req,12)[0]
     for label,raw,status in [('bad request magic',flip(req,0),2),('wrong pinned catalog bytes',flip(req,40+24+56*11),4),('wrong component ABI',change(req,desc+56+4,2),6),('wrong literal digest',flip(req,desc+24),7),('extra request byte',req+b'x',2)]:
      await bad(label,'build',{'request_b64':b64(raw)},'build',status)
     await bad('invalid base64','build',{'request_b64':'!!!!'},'input')
     await bad('noncanonical base64','validate',{'image_b64':'Zh=='},'input')
     await bad('oversized image base64','validate',{'image_b64':b64(b'a'*(MAX+1))},'input')
     d=await bad('bad ELF magic strict refusal','validate',{'image_b64':b64(flip(old,0))},'inspect',4);assert d['inspection']['status']==4
     forward=dict(patch_b64=b64(fs['forward.pzp']),before_sha256=h1,after_sha256=h2)
     await good('native explicit forward repair','repair',forward,new)
     await good('independent v2 authoring matches repair','build',{'request_b64':b64(fs['v2.pzs'])},new)
     reverse=dict(patch_b64=b64(fs['reverse.pzp']),before_sha256=h2,after_sha256=h1)
     await good('native explicit inverse repair','repair',reverse,old)
     await bad('patch wrong independent before digest','repair',dict(forward,before_sha256='0'*64),'input')
     await bad('patch wrong independent after digest','repair',dict(forward,after_sha256='0'*64),'input')
     await bad('patch malformed digest string','repair',dict(forward,before_sha256='x'),'input')
     await bad('patch original bytes corrupted','repair',dict(forward,patch_b64=b64(flip(fs['forward.pzp'],104))),'repair',4)
     await bad('patch replacement bytes corrupted','repair',dict(forward,patch_b64=b64(flip(fs['forward.pzp'],len(fs['forward.pzp'])-1))),'repair',5)
     await bad('patch trailing bytes','repair',dict(forward,patch_b64=b64(fs['forward.pzp']+b'x')),'repair',2)
     corrupt=flip(old,0)
     await bad('digest-valid patch creates structurally invalid result','repair',dict(patch_b64=b64(patch(old,corrupt)),before_sha256=h1,after_sha256=sha(corrupt)),'after-inspect',4)
     await bad('digest-valid patch has structurally invalid original','repair',dict(patch_b64=b64(patch(corrupt,old)),before_sha256=sha(corrupt),after_sha256=h1),'before-inspect',4)
     await bad('save digest mismatch','save',{'image_b64':b64(new),'sha256':h1},'save')
     await bad('save invalid strict ELF despite correct digest','save',{'image_b64':b64(corrupt),'sha256':sha(corrupt)},'inspect',4)
     assert not list(root.iterdir());ok('no publication by author/validate/repair or rejected save','filesystem oracle')
     d=await good('explicit native receiver save v1','save',{'image_b64':b64(old),'sha256':h1},old)
     p=Path(d['path']);assert d['saved'] and p.read_bytes()==old and stat.S_IMODE(p.stat().st_mode)==0o600
     d=await good('explicit native receiver save v2','save',{'image_b64':b64(new),'sha256':h2},new)
     q=Path(d['path']);assert d['saved'] and q.read_bytes()==new and stat.S_IMODE(q.stat().st_mode)==0o600
     await bad('duplicate publication rejected','save',{'image_b64':b64(new),'sha256':h2},'save')
     assert set(root.iterdir())=={p,q};ok('only exact authorized output files, mode 0600','filesystem oracle')
     # Legacy save remains reachable and no replacement allowed.
     reply=await s.call_tool('pz_save',{'manifest':m,'sha256':h1});assert reply.isError;ok('legacy save still refuses existing content-addressed file','MCP SDK')
     return p,q
  p,q=asyncio.run(mcp())
  # Direct CLI path does not start MCP. Compare actual output to same evidence.
  def direct(args,code=0):
   p=sp.run([sys.executable,'-S',R/'author.py',*map(str,args)],capture_output=True,timeout=20);assert p.returncode==code and p.stderr==b'',(p.args,p.returncode,p.stderr,p.stdout[:300]);return json.loads(p.stdout)
  d=direct(['contract']);assert d['catalog_sha256']==CATALOG_PIN;ok('direct CLI contract without site packages or MCP','host CLI')
  d=direct(['build',R/'fixtures/v1.pzs']);assert d['image_b64']==b64(old) and not d['saved'];ok('direct CLI native build','host CLI')
  d=direct(['validate',R/'fixtures/v2.elf']);assert d['sha256']==h2 and not d['executed'];ok('direct CLI strict inspection','host CLI')
  d=direct(['repair',R/'fixtures/forward.pzp','--before',h1,'--after',h2]);assert d['image_b64']==b64(new);ok('direct CLI digest-bound repair','host CLI')
  d=direct(['repair',R/'fixtures/forward.pzp','--before',h2,'--after',h1],2);assert d['phase']=='input';ok('direct CLI refusal diagnostics','host CLI')
  assert not list(cli.iterdir());ok('no implicit CLI publication','filesystem oracle')
  d=direct(['save',R/'fixtures/v2.elf','--sha256',h2,'--out',cli]);assert Path(d['path']).read_bytes()==new and stat.S_IMODE(Path(d['path']).stat().st_mode)==0o600;ok('direct CLI explicit non-executable save','host CLI')
  # Symlink destination and wrong output mode rejected; artifact never overwritten.
  linkroot=t/'symlink';linkroot.mkdir(mode=0o700);target=t/'target';target.write_bytes(b'untouched');(linkroot/(h2+'.elf')).symlink_to(target)
  d=direct(['save',R/'fixtures/v2.elf','--sha256',h2,'--out',linkroot],2);assert d['phase']=='save' and target.read_bytes()==b'untouched';ok('publication refuses existing symlink','host CLI')
  alias=t/'alias';alias.symlink_to(cli,target_is_directory=True)
  d=direct(['save',R/'fixtures/v1.elf','--sha256',h1,'--out',alias],2);assert d['phase']=='save';ok('publication refuses symlink root','host CLI')
  openroot=t/'public';openroot.mkdir(mode=0o755)
  d=direct(['save',R/'fixtures/v1.elf','--sha256',h1,'--out',openroot],2);assert d['phase']=='save';ok('publication refuses non-private root','host CLI')
  # Explicit reviewed execution authorization: copy exact saved bytes, chmod only separate fixture in isolated chroot.
  jail=t/'jail';jail.mkdir()
  for n,f,b in [('v1',p,old),('v2',q,new)]:
   assert f.read_bytes()==b and stat.S_IMODE(f.stat().st_mode)==0o600
   dest=jail/n;dest.write_bytes(b);dest.chmod(0o700)
  def run(n,data,args=()):
   return sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/'+n,*args],input=data,capture_output=True,timeout=15)
  def check(n,b,code=0,expected=b''):
   p=run(n,b);assert (p.returncode,p.stdout,p.stderr)==(code,expected,b''),(n,len(b),p.returncode,p.stdout,p.stderr)
  body=b'A\nB\nC\r'
  # Real behavioral failure retained: v1 emits CR count, not expected LF count.
  check('v1',body,expected=struct.pack('<QQ',len(body),1));assert body.count(b'\n')==2;ok('v1 known behavior defect reproduced (CR vs LF)','isolated reviewed native fixture')
  rng=random.Random(2701);cases=[b'',b'\n',b'\r',body,bytes(range(256)),b'\0\n\xff',b'\n'*4095,b'\n'*4096,b'\n'*4097,b'\n'*65535,b'\n'*65536]+[rng.randbytes(rng.randrange(65537)) for _ in range(30)]
  for i,b in enumerate(cases):
   check('v2',b,expected=struct.pack('<QQ',len(b),b.count(b'\n')));ok(f'repaired v2 independent oracle {i} length {len(b)}','isolated reviewed native fixture')
  for n in ('v1','v2'):
   check(n,b'X'*65537,2);ok(n+' oversize refusal','isolated reviewed native fixture')
   r=run(n,b'',('unexpected',));assert (r.returncode,r.stdout,r.stderr)==(1,b'',b'');ok(n+' invalid argv refusal','isolated reviewed native fixture')
  assert set(jail.iterdir())=={jail/'v1',jail/'v2'};ok('isolated execution creates no scratch files','filesystem oracle')
  assert p.read_bytes()==old and q.read_bytes()==new and stat.S_IMODE(p.stat().st_mode)==stat.S_IMODE(q.stat().st_mode)==0o600;ok('published artifacts never assigned execute permission','filesystem oracle')
 with open(out,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(sys.argv[1])
