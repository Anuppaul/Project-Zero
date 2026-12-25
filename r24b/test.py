import asyncio,csv,hashlib,json,os,random,resource,shutil,stat,subprocess as sp,sys,tempfile
from pathlib import Path
from mcp import ClientSession
from mcp.client.stdio import stdio_client
from client import params,result
ROOT=Path(__file__).resolve().parent
def oracle(b,v):
 vals=[('bytes',len(b)),('lf',b.count(b'\n')),('nul',b.count(b'\0')),('high',sum(x>=128 for x in b))]
 if v==2:vals.append(('cr',b.count(b'\r')))
 return ''.join(f'{k}={x}\n' for k,x in vals).encode()
def limits():
 for k,v in ((resource.RLIMIT_CPU,3),(resource.RLIMIT_FSIZE,1024*1024),(resource.RLIMIT_AS,64*1024*1024),(resource.RLIMIT_CORE,0),(resource.RLIMIT_NPROC,64)):
  resource.setrlimit(k,(v,v))
def run(args,b=b'',**kw):return sp.run(args,input=b,capture_output=True,timeout=8,preexec_fn=limits,**kw)
def cases():
 rng=random.Random(2402)
 return [b'',b'\0',b'\n',b'\r',b'\xff',bytes(range(256)),b'\0'*4095+b'\xff\n\r',b'\xff'*4096,b'\n'*4097,b'\x00\xff\n\r'*524288]+[rng.randbytes(rng.randrange(0,25000)) for _ in range(100)]
async def verify(versions,out):
 rows=[]
 def ok(case,impl):rows.append((case,impl,'PASS'))
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);root=t/'out';root.mkdir(mode=0o700);jail=t/'jail';jail.mkdir(mode=0o700)
  async with stdio_client(params(root)) as (read,write):
   async with ClientSession(read,write) as s:
    init=await s.initialize();assert init.serverInfo.name=='Project Zero native authoring';ok('MCP initialize '+init.protocolVersion,'SDK stdio')
    tools=await s.list_tools();assert {x.name for x in tools.tools}=={'pz_contract','pz_validate','pz_save'};ok('MCP tools list','SDK stdio')
    c=result(await s.call_tool('pz_contract'));assert c['receiver']=='R24-A native pz-decode' and c['schema']['properties']['version']['enum']==['PZ-BGF/1'];ok('contract','SDK stdio')
    for v in versions:
     manifest=json.loads((ROOT/f'app/byteaudit-v{v}.json').read_text());b=(ROOT/f'app/byteaudit-v{v}').read_bytes();digest=hashlib.sha256(b).hexdigest()
     args={'manifest':manifest};before=set(root.iterdir())
     info=result(await s.call_tool('pz_validate',args));assert info['sha256']==digest and info['size']==len(b) and not info['executed'] and set(root.iterdir())==before;ok(f'v{v} validate without persistence','MCP/native')
     bad=[({'manifest':dict(manifest,size=len(b)+1)},'length mismatch'),({'manifest':dict(manifest,records=['z64'])},'non ELF'),({'manifest':dict(manifest,records=['hGG'])},'malformed'),({'manifest':dict(manifest,target='other')},'wrong target'),({'manifest':dict(manifest,size=True)},'bool size'),({'manifest':dict(manifest,records=['h00\nz64'])},'newline injection')]
     for arg,label in bad:
      r=await s.call_tool('pz_validate',arg);assert r.isError and set(root.iterdir())==before;ok(f'v{v} {label}','MCP/native')
     for wrong in ('0'*64,'../bad','A'*64):
      r=await s.call_tool('pz_save',dict(args,sha256=wrong));assert r.isError and set(root.iterdir())==before;ok(f'v{v} digest refusal '+wrong[:8],'MCP/native')
     p=root/(digest+'.elf');sentinel=t/'sentinel';sentinel.write_bytes(b'keep');p.symlink_to(sentinel)
     r=await s.call_tool('pz_save',dict(args,sha256=digest));assert r.isError and p.is_symlink() and sentinel.read_bytes()==b'keep';p.unlink();ok(f'v{v} symlink refusal','MCP/native')
     info=result(await s.call_tool('pz_save',dict(args,sha256=digest)));assert Path(info['path'])==p and p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==0o600 and not info['executed'];ok(f'v{v} explicit save','MCP/native')
     old=p.stat().st_ino;r=await s.call_tool('pz_save',dict(args,sha256=digest));assert r.isError and p.stat().st_ino==old and p.read_bytes()==b;ok(f'v{v} duplicate refusal','MCP/native')
     # Explicit operator authorization only for independently reviewed exact fixture SHA.
     app=jail/'app';shutil.copyfile(p,app);assert hashlib.sha256(app.read_bytes()).hexdigest()==digest;app.chmod(0o700)
     for i,data in enumerate(cases()):
      r=run([app],data);assert (r.returncode,r.stdout,r.stderr)==(0,oracle(data,v),b''),(v,i,r);ok(f'v{v} native corpus {i}','native')
     for i,data in enumerate(cases()[:10]):
      r=run(['unshare','-Urnpf','--kill-child','chroot',str(jail),'/app'],data);assert (r.returncode,r.stdout,r.stderr)==(0,oracle(data,v),b''),(v,i,r);ok(f'v{v} isolated corpus {i}','MCP output/chroot')
     app.unlink()
     for opt in ('O0','O3'):
      exe=t/f'c-{v}-{opt}';sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-s','-'+opt,f'-DV2={v-1}',ROOT/'app/byteaudit.c','-o',exe],check=True)
      for i,data in enumerate(cases()):
       r=run([exe],data);assert (r.returncode,r.stdout,r.stderr)==(0,oracle(data,v),b'');ok(f'v{v} C {opt} corpus {i}','C')
     for exe in (ROOT/f'app/byteaudit-v{v}',t/f'c-{v}-O0',t/f'c-{v}-O3'):
      r=run([exe,'extra']);assert r.returncode and not r.stdout;ok(f'v{v} arity '+exe.name,'failure')
      fd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
      try:r=sp.run([exe],stdin=fd,capture_output=True,timeout=8);assert r.returncode and not r.stdout
      finally:os.close(fd)
      ok(f'v{v} read error '+exe.name,'failure')
      with open('/dev/full','wb') as full:r=sp.run([exe],input=b'abc',stdout=full,stderr=sp.PIPE,timeout=8);assert r.returncode
      ok(f'v{v} write error '+exe.name,'failure')
    r=await s.call_tool('not_a_tool',{});assert r.isError;ok('unknown tool refused','SDK stdio')
    assert all(p.suffix=='.elf' for p in root.iterdir());ok('no temporary residue','MCP/native')
  async with stdio_client(params(root)) as (read,write):
   async with ClientSession(read,write) as s:
    await s.initialize();v=versions[-1];m=json.loads((ROOT/f'app/byteaudit-v{v}.json').read_text())
    info=result(await s.call_tool('pz_validate',{'manifest':m}));assert (root/(info['sha256']+'.elf')).is_file();ok('restart validates saved artifact','SDK stdio')
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':asyncio.run(verify([1] if '--v1' in sys.argv else [1,2],Path(sys.argv[1])))
