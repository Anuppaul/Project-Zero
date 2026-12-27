"""Fresh installed signed public-lab native author gateway; external client only."""
if not __debug__:raise RuntimeError("Assertions required")
import asyncio,base64,json,stat,subprocess as sp,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28r'))
import lab_setup as L
def b64(v):return base64.b64encode(v).decode()
async def run(exes,base,out):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 import hashlib
 rows=[]
 def check(n,v):assert v,n;rows.append(n);print(n,flush=True)
 args=L.launcher(base,out)
 async with stdio_client(StdioServerParameters(command=sys.executable,args=args)) as (rd,wr):
  async with ClientSession(rd,wr) as s:
   await s.initialize()
   check('ten exact installed tools',{x.name for x in (await s.list_tools()).tools}=={f'pz_author{v}_{n}' for v in ('','_v2') for n in ('contract','build','validate','repair','save')})
   async def call(n,a={}):
    x=await s.call_tool('pz_author_'+n,a);assert not x.isError,(n,x);return x.structuredContent or json.loads(x.content[0].text)
   x=await call('contract');check('pinned v1 catalog and active authority',x['catalog_sha256']=='b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c' and x['authority_snapshot_sha256']==json.loads((base/'context.json').read_text())['authority_snapshot_sha256'])
   for n in ('leased-publisher','leased-recover','leased-inventory'):
    req=(exes/(n+'.pzs')).read_bytes();elf=(exes/(n+'.elf')).read_bytes();sha=hashlib.sha256(elf).hexdigest();q=out/(sha+'.elf')
    x=await call('build',{'request_b64':b64(req)});check(n+' exact native build',x['ok'] and x['image_b64']==b64(elf) and x['sha256']==sha and not x['executed'] and not x['saved'] and not q.exists())
    x=await call('validate',{'image_b64':b64(elf)});check(n+' strict validation',x['ok'] and x['sha256']==sha and not x['executed'])
    a={'image_b64':b64(elf),'sha256':sha};x=await call('save',a);check(n+' exact nonexecutable save',x['ok'] and x['saved'] and not x['executed'] and Path(x['path'])==q and q.read_bytes()==elf and stat.S_IMODE(q.stat().st_mode)==0o600)
    x=await call('save',a);check(n+' duplicate refused',not x['ok'] and q.read_bytes()==elf)
 return rows
def main(exes,work,report):
 work.mkdir(mode=0o700);base=work/'lab'
 sp.run([sys.executable,'-B',str(ROOT/'r28r/lab_setup.py'),str(base)],check=True,timeout=120)
 out=work/'out';out.mkdir(mode=0o700)
 rows=asyncio.run(run(exes,base,out))
 assert len(list(out.iterdir()))==3
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
