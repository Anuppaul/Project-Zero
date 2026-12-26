"""External exact authoring, native runtime and independent differential oracle."""
import asyncio,base64,hashlib,json,os,pathlib,random,shutil,stat,struct,subprocess as sp,sys,time
from layout import evidence,CAT_PIN,sha,MAX
from workflow import summary,profile,jsonline
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
if not __debug__:raise RuntimeError('assertions required')
ROWS=[]
def check(n,truth=True):assert truth,n;ROWS.append(n);print(n,flush=True)
def b64(b):return base64.b64encode(b).decode()
APPS=(('v7.elf',ROOT/'r28w/fixtures/v7.elf',ROOT/'r28w/fixtures/v7.pzs',''),('inventory-summary.elf',R/'fixtures/inventory-summary.elf',R/'fixtures/inventory-summary.pzs',''),('csv-profile.elf',ROOT/'r24e/fixtures/csv-profile-v2',ROOT/'r24e/fixtures/csv-profile-v2.pzs','_v2'))
async def author(base,out):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 kit=base/'administrative/project-zero-dbes-host-launch-kit-1.1.0-lab.1-linux-x86_64/launch/host_launch.py'
 args=['-I','-B',str(kit),'--overlay-parent',str(base/'administrative'),'mcp','--control',str(base/'administrative'),'--parent',str(base/'managed'),'--anchor',str(base/'anchor'),'--out',str(out)]
 async with stdio_client(StdioServerParameters(command=sys.executable,args=args)) as (rd,wr):
  async with ClientSession(rd,wr) as s:
   await s.initialize();ts=await s.list_tools();check('installed ten author tools',{x.name for x in ts.tools}=={f'pz_author{v}_{n}' for v in ('','_v2') for n in ('contract','build','validate','repair','save')})
   async def call(v,n,a={}):
    x=await s.call_tool('pz_author'+v+'_'+n,a);assert not x.isError,(n,x);return x.structuredContent or json.loads(x.content[0].text)
   authority=json.loads((base/'context.json').read_text())['authority_snapshot_sha256']
   for v,pin,n in [('',CAT_PIN,11),('_v2','361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105',20)]:
    x=await call(v,'contract');check('catalog and active signed lab authority '+(v or 'v1'),x['catalog_sha256']==pin and len(x['catalog_entries'])==n and x['authority_snapshot_sha256']==authority)
   for name,elf,req,v in APPS:
    b=elf.read_bytes();x=await call(v,'build',{'request_b64':b64(req.read_bytes())});check(name+' exact native build',x['ok'] and x['image_b64']==b64(b) and x['sha256']==sha(b) and not x['executed'] and not x['saved'])
    x=await call(v,'validate',{'image_b64':b64(b)});check(name+' native strict validation',x['ok'] and x['sha256']==sha(b) and not x['executed'])
   check('build and validation never implicitly save',not list(out.iterdir()))
   for name,elf,req,v in APPS:
    b=elf.read_bytes();a={'image_b64':b64(b),'sha256':sha(b)}
    x=await call(v,'save',a);p=out/(sha(b)+'.elf');check(name+' explicit exact mode-0600 save',x['ok'] and x['saved'] and not x['executed'] and pathlib.Path(x['path'])==p and p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==0o600)
    x=await call(v,'save',a);check(name+' duplicate refused',not x['ok'] and p.read_bytes()==b)
   for name,elf,req,v in APPS:
    b=elf.read_bytes();x=await call(v,'save',{'image_b64':b64(b),'sha256':'0'*64});check(name+' wrong digest refused',not x['ok'] and len(list(out.iterdir()))==3)
def row(*v):return (','.join(f'{i:06}' for i in v)+'\n').encode()
def data(rows):return b''.join(row(*x) for x in rows)
def main(work,report):
 work.mkdir(mode=0o700,exist_ok=True);report.mkdir(exist_ok=True)
 for n,b in evidence().items():check('independent literal fixture '+n,(R/'fixtures'/n).read_bytes()==b)
 exe=R/'fixtures/inventory-summary.elf';elf=exe.read_bytes()
 ph=[struct.unpack_from('<IIQQQQQQ',elf,64+56*i) for i in range(4)]
 check('static one RX load and NX stack',[(p[0],p[1]) for p in ph]==[(1,5),(0,0),(0,0),(0x6474e551,6)] and ph[0][5]==ph[0][6]==len(elf))
 base=work/'lab';sp.run([sys.executable,'-B',str(ROOT/'r28r/lab_setup.py'),str(base)],check=True,timeout=120)
 out=work/'out';out.mkdir(mode=0o700);asyncio.run(author(base,out))
 jail=work/'jail';jail.mkdir(mode=0o700)
 for name,f,req,v in APPS:
  b=f.read_bytes();p=jail/name;shutil.copyfile(out/(sha(b)+'.elf'),p);p.chmod(0o700);check('reviewed exact execution copy '+name,p.read_bytes()==b)
 check('jail contains only three static applications',sorted(p.name for p in jail.iterdir())==sorted(a[0] for a in APPS))
 cmd=['unshare','-Urn','chroot',str(jail),'/inventory-summary.elf']
 generic=cmd[:-1]+['/csv-profile.elf']
 def run(label,inp,want=None,code=0,args=()):
  z=sp.run(cmd+list(args),input=inp,capture_output=True,timeout=8);assert z.returncode==code and not z.stderr and z.stdout==(jsonline(want) if want is not None else b''),(label,z.returncode,z.stdout,z.stderr)
  check(label)
 def valid(label,rows):run(label,data(rows),summary(rows))
 valid('empty input yields null snapshot statistics',[])
 valid('minimum values singleton',[(0,0,0)])
 valid('maximum values singleton',[(999999,999999,999999)])
 valid('counter ranges independent / actual first last',[(999999,0,2),(0,999999,1),(4,7,999999),(3,8,0)])
 valid('duplicate snapshots retained not deduplicated',[(1,2,3)]*8)
 valid('full 3120 row boundary',[(i,999999-i,i%7) for i in range(MAX)])
 run('3121st row refused without summary',row(1,2,3)*(MAX+1),code=2)
 run('first extra byte beyond 3120 rows refused',row(0,0,0)*MAX+b'0',code=2)
 run('unexpected argument refused',b'',code=1,args=('unexpected',))
 base_row=row(123456,654321,987654)
 for n in range(1,21):run(f'truncated record length {n}',base_row[:n],code=6)
 for n in range(1,21):run(f'complete row followed by truncated length {n}',base_row+base_row[:n],code=6)
 for i in range(21):
  for b in (0,32,47,58,255):
   run(f'wrong byte at position {i:02} value {b:03}',base_row[:i]+bytes([b])+base_row[i+1:],code=6)
 for label,b in [('CRLF',base_row[:-1]+b'\r\n'),('header',b'received,packed,rejected\n'),('quoted',b'"123456",654321,987654\n'),('variable width',b'1,2,3\n'),('empty record',b'\n'),('negative',b'-00001,000000,000000\n'),('extra field',b'000000,000000,000000,0\n')]:run('schema rejects '+label,b,code=6)
 rng=random.Random(28024)
 for i in range(50):
  rows=[tuple(rng.randrange(1000000) for _ in range(3)) for _ in range(rng.randrange(1,100))]
  valid(f'seeded independent numeric oracle {i:02}',rows)
  if i<10:
   z=sp.run(generic,input=data(rows),capture_output=True,timeout=8)
   check(f'generic frozen CSV profile cross-oracle {i:02}',z.returncode==0 and not z.stderr and z.stdout==jsonline(profile(rows)))
 # Schema is intentionally stricter than syntax-only CSV.
 b=b'1,2,3\n';z=sp.run(generic,input=b,capture_output=True,timeout=8)
 check('generic CSV profile accepts non-inventory valid CSV while schema rejects',z.returncode==0 and json.loads(z.stdout)['rows']==1)
 # Actual small fragmented input, EOF required, no report before EOF.
 p=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
 import select
 try:
  for b in base_row*3:
   p.stdin.write(bytes([b]));p.stdin.flush();time.sleep(.002)
  check('one-byte fragmented writes with live producer emit no premature summary',not select.select([p.stdout],[],[],.1)[0])
  p.stdin.close();p.stdin=None;q,err=p.communicate(timeout=5)
  check('fragmented EOF exact aggregate',p.returncode==0 and not err and q==jsonline(summary([(123456,654321,987654)]*3)))
 finally:
  if p.poll() is None:p.kill();p.wait()
 rd=os.open(jail,os.O_RDONLY)
 try:
  z=sp.run(cmd,stdin=rd,capture_output=True,timeout=5);check('directory input I/O error no success output',z.returncode==3 and not z.stdout and not z.stderr)
 finally:os.close(rd)
 with open('/dev/full','wb') as f:
  z=sp.run(cmd,input=base_row,stdout=f,stderr=sp.PIPE,timeout=5);check('output ENOSPC explicit I/O exit',z.returncode==3 and not z.stderr)
 rd,wr=os.pipe();os.close(rd)
 try:
  z=sp.run(cmd,input=base_row,stdout=wr,stderr=sp.PIPE,timeout=5);check('broken output pipe explicit I/O exit not SIGPIPE',z.returncode==3 and not z.stderr)
 finally:os.close(wr)
 check('saved originals remain non-executable',all(stat.S_IMODE(p.stat().st_mode)==0o600 for p in out.iterdir()))
 (report/'native.txt').write_text('\n'.join(ROWS)+'\n')
 sp.run(['unshare','-Urn',sys.executable,'-B',str(R/'workflow.py'),str(jail),str(report)],check=True,timeout=120)
 sp.run(['unshare','-Urn',sys.executable,'-B',str(R/'sinks.py'),str(jail/'v7.elf'),str(report/'sinks.txt')],check=True,timeout=90)
 print(len(ROWS),'native/author groups;',len((report/'workflow.txt').read_text().splitlines()),'workflow groups;',len((report/'sinks.txt').read_text().splitlines()),'additional sink groups',flush=True)
if __name__=='__main__':main(*map(lambda a:pathlib.Path(a).resolve(),sys.argv[1:]))
