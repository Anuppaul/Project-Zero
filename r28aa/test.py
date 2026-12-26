"""Installed native authoring and independent publication verification."""
import asyncio,base64,json,os,pathlib,shutil,stat,struct,subprocess as sp,sys
from layout import evidence,CAT_PIN,sha,inputs
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
if not __debug__:raise RuntimeError('assertions required')
ROWS=[]
def check(n,b=True):assert b,n;ROWS.append(n);print(n,flush=True)
def b64(b):return base64.b64encode(b).decode()
async def author(base,out):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 kit=base/'administrative/project-zero-dbes-host-launch-kit-1.1.0-lab.1-linux-x86_64/launch/host_launch.py'
 args=['-I','-B',str(kit),'--overlay-parent',str(base/'administrative'),'mcp','--control',str(base/'administrative'),'--parent',str(base/'managed'),'--anchor',str(base/'anchor'),'--out',str(out)]
 
 async with stdio_client(StdioServerParameters(command=sys.executable,args=args)) as (rd,wr):
  async with ClientSession(rd,wr) as s:
   await s.initialize();ts=await s.list_tools();check('installed exact ten author tools',{x.name for x in ts.tools}=={f'pz_author{v}_{n}' for v in ('','_v2') for n in ('contract','build','validate','repair','save')})
   async def call(n,a={}):
    x=await s.call_tool('pz_author_'+n,a);assert not x.isError,(n,x);return x.structuredContent or json.loads(x.content[0].text)
   x=await call('contract');check('exact v1 catalog and signed active lab authority',x['catalog_sha256']==CAT_PIN and len(x['catalog_entries'])==11 and x['authority_snapshot_sha256']==json.loads((base/'context.json').read_text())['authority_snapshot_sha256'])
   for name in ('receipt-publisher','receipt-inspect'):
    req=(R/'fixtures'/(name+'.pzs')).read_bytes();elf=(R/'fixtures'/(name+'.elf')).read_bytes()
    x=await call('build',{'request_b64':b64(req)});check(name+' exact build',x['ok'] and x['image_b64']==b64(elf) and x['sha256']==sha(elf) and not x['executed'] and not x['saved'])
    x=await call('validate',{'image_b64':b64(elf)});check(name+' strict validation',x['ok'] and x['sha256']==sha(elf) and not x['executed'])
    q=out/(sha(elf)+'.elf');check(name+' no implicit save',not q.exists())
    a={'image_b64':b64(elf),'sha256':sha(elf)};x=await call('save',a)
    check(name+' explicit exact 0600 save',x['ok'] and x['saved'] and not x['executed'] and pathlib.Path(x['path'])==q and q.read_bytes()==elf and stat.S_IMODE(q.stat().st_mode)==0o600)
    x=await call('save',a);check(name+' duplicate refused',not x['ok'] and q.read_bytes()==elf)
    x=await call('save',dict(a,sha256='0'*64));check(name+' wrong digest refused',not x['ok'] and not (out/('0'*64+'.elf')).exists())
def main(work,report):
 work.mkdir(mode=0o700,exist_ok=True);report.mkdir(exist_ok=True)
 for n,b in evidence().items():check('independent literal fixture '+n,(R/'fixtures'/n).read_bytes()==b)
 elf=(R/'fixtures/receipt-publisher.elf').read_bytes();req=(R/'fixtures/receipt-publisher.pzs').read_bytes()
 ph=[struct.unpack_from('<IIQQQQQQ',elf,64+56*i) for i in range(4)]
 check('static one RX load and NX stack',[(p[0],p[1]) for p in ph]==[(1,5),(0,0),(0,0),(0x6474e551,6)] and ph[0][5]==ph[0][6]==len(elf))
 for n,b in inputs().items():check('exact distinct frozen embedded '+n,elf.count(b)==1 and req.count(b)==1)
 _,_,ncat,nc,nr,entry,eo,ln,res=struct.unpack_from('<8s8I',req)
 check('reused write_all and SHA-256 components; four exact relocations',nc==3 and nr==4 and entry==eo==res==0 and struct.unpack_from('<I',req,40+ncat+56)[0]==101 and struct.unpack_from('<I',req,40+ncat+112)[0]==1)
 base=work/'lab';sp.run([sys.executable,'-B',str(ROOT/'r28r/lab_setup.py'),str(base)],check=True,timeout=120)
 out=work/'out';out.mkdir(mode=0o700);asyncio.run(author(base,out))
 jail=work/'jail';jail.mkdir(mode=0o700);p=jail/'receipt-publisher.elf';shutil.copyfile(out/(sha(elf)+'.elf'),p);p.chmod(0o700)
 check('only reviewed publisher in jail, no app paths or libraries',list(jail.iterdir())==[p] and p.read_bytes()==elf)
 for script,name,timeout in [('publish_test.py','publication.txt',150),('fault_test.py','fault.txt',90),('xorg_test.py','',120)]:
  sp.run(['unshare','-Urn',sys.executable,'-B',str(R/script),str(p),str(report/name)],check=True,timeout=timeout)
 check('jail still contains only publisher; no cwd staging or core file',list(jail.iterdir())==[p] and p.read_bytes()==elf)
 check('saved originals remain nonexecutable',len(list(out.iterdir()))==2 and all(stat.S_IMODE(q.stat().st_mode)==0o600 for q in out.iterdir()))
 inspector=work/'receipt-inspect.elf';ib=(R/'fixtures/receipt-inspect.elf').read_bytes();shutil.copyfile(out/(sha(ib)+'.elf'),inspector);inspector.chmod(0o700)
 sp.run([sys.executable,'-B',str(R/'inspect_test.py'),str(inspector),str(report)],check=True,timeout=90)
 (report/'native.txt').write_text('\n'.join(ROWS)+'\n')
 print(len(ROWS),'native author groups;',len((report/'publication.txt').read_text().splitlines()),'publication/recovery groups;',len((report/'fault.txt').read_text().splitlines()),'argument/fault groups;',len((report/'xorg.txt').read_text().splitlines()),'actual Xorg groups;',len((report/'inspect.txt').read_text().splitlines()),'receipt inspector groups',flush=True)
if __name__=='__main__':main(*map(lambda a:pathlib.Path(a).resolve(),sys.argv[1:]))
