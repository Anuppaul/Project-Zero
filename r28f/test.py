"""External package/security/oracle tests; no generated executable instructions."""
import argparse,asyncio,base64,csv,fcntl,gzip,io,json,os,shutil,stat,struct,subprocess as sp,sys,tarfile,tempfile
from pathlib import Path
from verify_release import validate,extract,verify_installed,sha,tar_bytes,CAP
R=Path(__file__).resolve().parent;ROOT=R.parent
PIN='361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105'
def b64(b):return base64.b64encode(b).decode()
def receipt(b):
 h=14695981039346656037
 for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
 return struct.pack('<QQ',len(b),h)+b
def crc32c(data):
 c=0xffffffff
 for b in data:
  c^=b
  for _ in range(8):c=(c>>1)^((0x82f63b78) if c&1 else 0)
 return c^0xffffffff
def record(gen,key,data):
 b=bytearray(4096);struct.pack_into('<QI4sQII',b,0,gen,1,b'PZT1',key,len(data),0);b[32:32+len(data)]=data;struct.pack_into('<I',b,4092,crc32c(b[:4092]));return bytes(b)
def main(dist,verifier,report):
 m=json.loads((dist/'release.json').read_text());raw=(dist/m['archive']).read_bytes();ap,mp=m['archive_sha256'],m['manifest_sha256']
 files,dirs,manifest=validate(raw,ap,mp);rows=[]
 def check(n,condition):assert condition,n;rows.append((n,'PASS'))
 def refuse(n,f):
  try:f()
  except (ValueError,KeyError,OSError,tarfile.TarError,EOFError,TypeError):check(n,True)
  else:raise AssertionError(n)
 def run(argv,data=b'',**kw):return sp.run(argv,input=data,capture_output=True,timeout=30,env={},**kw)
 def expect(n,p,code=0,out=b'',err=b''):check(n,(p.returncode,p.stdout,p.stderr)==(code,out,err))
 check('exact archive pins and inventory',len(files)==m['file_count'] and len(dirs)+1==m['directory_count'] and sha(files['MANIFEST.json'][0])==mp)
 refuse('wrong archive pin',lambda:validate(raw,'0'*64,mp));refuse('wrong manifest pin',lambda:validate(raw,ap,'0'*64))
 refuse('truncated archive',lambda:validate(raw[:-1],ap,mp))
 def repack(f,d):return gzip.compress(tar_bytes(f,d),mtime=0)
 def mutant(name,f,d):
  b=repack(f,d);refuse(name,lambda:validate(b,sha(b),mp))
 a=files.copy();a['README.md']=(a['README.md'][0]+b'x',0o644);mutant('repinned altered member',a,dirs)
 a=files.copy();del a['NOTICE'];mutant('repinned missing member',a,dirs)
 a=files.copy();a['extra']=(b'x',0o644);mutant('repinned extra member',a,dirs)
 a=files.copy();a['../escape']=(b'x',0o644);mutant('repinned traversal',a,dirs)
 a=files.copy();a['/escape']=(b'x',0o644);mutant('repinned absolute path',a,dirs)
 d=dirs.copy();d['sdk']=0o755;mutant('repinned directory mode',files,d)
 a=files.copy();a['apps/csv-profile']=(a['apps/csv-profile'][0],0o644);mutant('repinned executable mode',a,dirs)
 # Independently compare all old members to the exact original RC2 archive.
 old=(ROOT/'r28e/dist/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz').read_bytes()
 check('legacy RC2 archive identity',sha(old)==manifest['legacy_archive_sha256'])
 with tarfile.open(fileobj=io.BytesIO(old),mode='r:gz') as t:
  for x in t:
   name='legacy-rc2'+x.name[len('project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64'):]
   if x.isdir():check('legacy exact dir '+name,dirs[name]==x.mode)
   else:check('legacy exact file '+name,files[name]==(t.extractfile(x).read(),x.mode))
 # Independent current SDK archive comparison, including its original manifest.
 sdkraw=(ROOT/'r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz').read_bytes()
 check('SDK archive identity',sha(sdkraw)==manifest['sdk_archive_sha256'])
 with tarfile.open(fileobj=io.BytesIO(sdkraw),mode='r:gz') as t:
  for x in t:check('SDK exact file '+x.name,files['sdk/'+x.name]==(t.extractfile(x).read(),x.mode))
 with tempfile.TemporaryDirectory(prefix='r28f-test-',dir=ROOT) as td:
  t=Path(td);j=t/'candidate';extract(files,dirs,j);verify_installed(files,dirs,j);check('fresh external exact extraction',True)
  refuse('no-replace external extraction',lambda:extract(files,dirs,j))
  ack=('VERIFIED '+mp+'\n').encode()
  def native(path=j,args=()):
   return run([shutil.which('bash'),'-c','exec 3<"$1"; shift; exec "$@"','verify',str(path),str(verifier),*args])
  def bad(n,p=None):
   r=native() if p is None else p
   expect(n,r,1)
  expect('native exact tree',native(),out=ack)
  bad('native extra arguments',native(args=('x',)))
  bad('native FD3 regular file',native(j/'README.md'))
  bad('new native verifier refuses legacy root',native(j/'legacy-rc2'))
  old_deploy=ROOT/'r28e/dbes-deploy-rc2';check('old native admission exact executable',sha(old_deploy.read_bytes())=='6ff43c5f8f6acadfd893057d9fec659d5f760480eb7047178ae6900eec5f7698')
  oldroot=t/'old-admission';oldroot.mkdir(mode=0o700)
  expect('old RC2 native admission rejects new candidate',run([shutil.which('bash'),'-c','exec 3<"$1"; shift; exec "$@"','admit',str(oldroot),str(old_deploy),'admit'],raw),1)
  check('old RC2 admission creates no residue',not list(oldroot.iterdir()))
  p=run([verifier]);bad('native missing FD3',p)
  # Mutate every file, then restore exact bytes; verify native refuses each.
  for name,(b,mode) in sorted(files.items()):
   p=j/name
   p.write_bytes(bytes([b[0]^1])+b[1:] if b else b'x')
   bad('native byte mutation '+name)
   p.write_bytes(b)
  for name,mode in sorted({'':0o700,**dirs}.items()):
   p=j/name;p.chmod(0o755 if mode==0o700 else 0o700)
   bad('native directory mode '+(name or 'root'));p.chmod(mode)
  p=j/'apps/csv-profile';b,mode=files['apps/csv-profile'];p.chmod(0o644);bad('native wrong executable mode');p.chmod(mode)
  p.write_bytes(b[:-1]);bad('native truncated file');p.write_bytes(b)
  p.unlink();bad('native missing file');p.symlink_to('/dev/null');bad('native symlink file');p.unlink();os.mkfifo(p,mode);bad('native FIFO file');p.unlink();p.write_bytes(b);p.chmod(mode)
  other=t/'hardlink-target';os.link(p,other);bad('native external hardlink');other.unlink()
  extra=j/'sdk/extra';extra.write_bytes(b'x');bad('native extra file');extra.unlink()
  extra.mkdir();bad('native extra directory');extra.rmdir()
  d=j/'apps';ren=t/'apps';d.rename(ren);bad('native missing directory');d.symlink_to(ren,target_is_directory=True);bad('native symlink directory');d.unlink();ren.rename(d)
  # Native lock is a cooperative root read lock, not a same-UID sandbox.
  fd=os.open(j,os.O_RDONLY|os.O_DIRECTORY)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);bad('native contended lock')
  finally:os.close(fd)
  verify_installed(files,dirs,j);expect('native exact tree after restoration',native(),out=ack)
  # Runtime verified in a fresh no-library/no-procfs chroot with all paths rooted at candidate.
  unshare=shutil.which('unshare');chroot=shutil.which('chroot')
  assert unshare and chroot
  def iso(name,args=(),data=b'',fds=()):
   return run([unshare,'-Urnpf','--kill-child',chroot,str(j),'/'+name,*args],data,pass_fds=tuple(fds))
  # Verify from a separate minimal chroot while FD3 grants only candidate read access.
  jail=t/'verifier-jail';jail.mkdir();shutil.copy(verifier,jail/'verify')
  expect('native verifier in no-library chroot',run([shutil.which('bash'),'-c','exec 3<"$1"; shift; exec "$@"','verify',str(j),unshare,'-Urnpf','--kill-child',chroot,str(jail),'/verify']),out=ack)
  sm=json.loads(files['sdk/manifest.json'][0]);pairs=[(x['name'],'sdk/'+x['request'],'sdk/'+x['elf'],x['pin']) for x in sm['examples']]+[('csv-profile','authoring/csv-profile-v2.pzs','apps/csv-profile',PIN)]
  for name,request,exe,pin in pairs:
   b=files[exe][0];expect('current exact isolated rebuild '+name,iso('sdk/bin/pz-sdk',(pin,),files[request][0]),out=b)
   p=iso('sdk/bin/pz-core',('inspect',),b);check('current strict native inspect '+name,p.returncode==0 and p.stdout[:8]==b'PZINSP01')
  for name in ('r27a/fixtures/v2','r24d/fixtures/v2','r26a/fixtures/v10','r26b/fixtures/relay','r26c/fixtures/mirror'):
   p='legacy-rc2/'+name;w=files[p+'.pzs'][0];cl=struct.unpack_from('<I',w,12)[0];pin=sha(w[40:40+cl]);expect('legacy isolated exact rebuild '+name,iso('legacy-rc2/r26a/pz-sdk',(pin,),w),out=files[p+'.elf'][0])
  expect('legacy LogCount runtime',iso('legacy-rc2/r24a/app/logcount-v2',data=b'INFO a\nDEBUG b\nERROR c\n'),out=b'info=1\nwarn=0\nerror=1\ndebug=1\nother=0\n')
  expect('legacy ByteAudit runtime',iso('legacy-rc2/r24b/app/byteaudit-v2',data=b'a\x00\xff\r\n'),out=b'bytes=5\nlf=1\nnul=1\nhigh=1\ncr=1\n')
  expect('legacy ByteTally runtime',iso('legacy-rc2/r27a/fixtures/v2.elf',data=b'a\nb\r\n'),out=struct.pack('<QQ',5,2))
  d='বাংলা\n😀'.encode()
  expect('current TextCount runtime',iso('sdk/examples/textcount',data=d),out=struct.pack('<q',len(d.decode())))
  expect('current TextSummary runtime',iso('sdk/examples/text-summary',data=d),out=struct.pack('<QQQ',len(d),len(d.decode()),d.count(b'\n')))
  expect('current TextFingerprint runtime',iso('sdk/examples/text-fingerprint',data=d),out=struct.pack('<QQ',len(d),len(d.decode()))+bytes.fromhex(sha(d)))
  expect('current CSV runtime',iso('apps/csv-profile',data=b'a,b\n"",c\n'),out=b'{"bytes":9,"rows":2,"fields":4,"empty_fields":1,"quoted_fields":1,"min_columns":2,"max_columns":2,"ragged_rows":0}\n')
  expect('current CSV malformed refusal',iso('apps/csv-profile',data=b'a,"bad'),6)
  expect('current add64 runtime',iso('sdk/examples/add64',data=struct.pack('<QQ',2**64-1,5)),out=struct.pack('<Q',4))
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as dst:
   src.write(b'package-relay');src.seek(0);req=struct.pack('<8s6I2Q',b'PZIOREQ1',1,src.fileno(),dst.fileno(),13,1000,0,0,0)
   expect('current native relay',iso('sdk/examples/native-relay',data=req,fds=(src.fileno(),dst.fileno())),out=struct.pack('<Q',13));dst.seek(0);check('current exact relayed bytes',dst.read()==b'package-relay')
  # Real persistent operations outside immutable candidate.
  src=t/'src';dst=t/'dst';vault=t/'vault'
  for p in (src,dst,vault):p.mkdir(mode=0o700)
  kit=j/'sdk';legacy=j/'legacy-rc2';payload=b'package\0\xff';rec=record(1,42,payload)
  expect('current store commit',run([kit/'bin/store-commit',src],rec))
  expect('current NoteMirror runtime',run([kit/'examples/note-mirror',kit/'bin/store-get',kit/'bin/local-exchange',kit/'bin/store-commit',kit/'lib/network-sdk-v1.1.bin',src,dst],struct.pack('<8sQQQ',b'PZMIRR01',1,1,42)),out=receipt(payload))
  expect('current store readback',run([kit/'bin/store-get',dst],struct.pack('<QQ',1,42)),out=payload)
  for cmd in ('store-check','store-recover'):expect('current '+cmd,run([kit/'bin'/cmd,dst]))
  expect('current store snapshot',run([kit/'bin/store-snapshot',dst]),out=b'PZTV1\0\0\0'+struct.pack('<Q',1)+rec)
  nv=legacy/'r24c/app/notevault-v2';base=[nv,legacy/'sdk/bin',vault]
  expect('legacy NoteVault put',run(base+['put','1','42','retained']))
  expect('legacy NoteVault get',run(base+['get','latest','42']),out=b'retained')
  expect('legacy NoteVault delete',run(base+['delete','2','42']))
  expect('legacy NoteVault history',run(base+['get','1','42']),out=b'retained')
  expect('legacy NoteVault latest deleted',run(base+['get','latest','42']),4)
  # Current Signal Panel live authenticated display (external harness).
  gui=t/'gui.txt';p=sp.run([unshare,'-Urn',sys.executable,str(ROOT/'r26e/gui_test.py'),str(kit/'examples/signal-panel'),str(gui)],capture_output=True,timeout=45)
  check('current authenticated Xorg GUI 9 groups',p.returncode==0 and len(gui.read_text().splitlines())==9)
  # Both actual installed host versions, no pycache mutation.
  def cli(script,args):
   p=sp.run([sys.executable,'-BS',script,*args],capture_output=True,timeout=30);assert p.returncode==0,p.stderr
   return json.loads(p.stdout)
  c=cli(j/'host/author.py',['--kit',kit,'--version','2','contract']);check('current CLI canonical contract',c['catalog_sha256']==PIN and len(c['catalog_entries'])==20)
  c=cli(legacy/'host/author.py',['--candidate',legacy,'contract']);check('legacy CLI contract',len(c['catalog_entries'])==11)
  b=cli(j/'host/author.py',['--kit',kit,'--version','2','build',j/'authoring/csv-profile-v2.pzs']);check('current CLI build',b['ok'] and base64.b64decode(b['image_b64'])==files['apps/csv-profile'][0] and not b['executed'])
  b=cli(legacy/'host/author.py',['--candidate',legacy,'build',legacy/'r27a/fixtures/v2.pzs']);check('legacy CLI build',b['ok'] and base64.b64decode(b['image_b64'])==files['legacy-rc2/r27a/fixtures/v2.elf'][0])
  asyncio.run(mcp(j,t,check))
  verify_installed(files,dirs,j);expect('final native exact tree after runtime tests',native(),out=ack)
 with report.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','status']);w.writerows(rows)
 print(len(rows),'case groups PASS')
async def mcp(j,t,check):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 for current in (True,False):
  name='current' if current else 'legacy';base=j if current else j/'legacy-rc2';kit=j/'sdk' if current else base;out=t/(name+'-saved');out.mkdir(mode=0o700)
  async with stdio_client(StdioServerParameters(command=sys.executable,args=['-B',str(base/'host/server.py'),'--kit' if current else '--candidate',str(kit),'--out',str(out)])) as (rd,wr):
   async with ClientSession(rd,wr) as c:
    await c.initialize();tools=await c.list_tools();names={x.name for x in tools.tools}
    expected={f'pz_author{v}_{n}' for v in (('','_v2') if current else ('',)) for n in ('contract','build','validate','repair','save')}
    if not current:expected|={'pz_contract','pz_validate','pz_save'}
    check(name+' installed MCP exact inventory',names==expected)
    async def call(tool,args={}):
     r=await c.call_tool(tool,args);assert not r.isError,(tool,r)
     return r.structuredContent or json.loads(r.content[0].text)
    async def author_flow(pre,wire,elf,patch,old,new):
     d=await call(pre+'_contract');check(name+' '+pre+' contract',d['version']=='PZ-AUTHOR/'+('2' if pre.endswith('v2') else '1'))
     x=await call(pre+'_build',{'request_b64':b64(wire)});check(name+' '+pre+' build',x['ok'] and not x['executed'] and base64.b64decode(x['image_b64'])==elf)
     x=await call(pre+'_validate',{'image_b64':b64(elf)});check(name+' '+pre+' validate',x['ok'] and x['sha256']==sha(elf))
     x=await call(pre+'_repair',{'patch_b64':b64(patch),'before_sha256':sha(old),'after_sha256':sha(new)});check(name+' '+pre+' repair',x['ok'] and base64.b64decode(x['image_b64'])==new)
     check(name+' '+pre+' no implicit output',not list(out.iterdir()))
     x=await call(pre+'_save',{'image_b64':b64(elf),'sha256':sha(elf)});p=out/(sha(elf)+'.elf');check(name+' '+pre+' exact save',x['ok'] and p.read_bytes()==elf and stat.S_IMODE(p.stat().st_mode)==0o600)
     x=await call(pre+'_save',{'image_b64':b64(elf),'sha256':sha(elf)});check(name+' '+pre+' duplicate refusal',not x['ok']);p.unlink()
    if current:
     old=(j/'authoring/csv-profile-v1').read_bytes();new=(j/'apps/csv-profile').read_bytes();patch=(j/'authoring/forward.pzp').read_bytes()
     await author_flow('pz_author',(kit/'requests/native-relay.pzs').read_bytes(),(kit/'examples/native-relay').read_bytes(),patch,old,new)
     await author_flow('pz_author_v2',(j/'authoring/csv-profile-v2.pzs').read_bytes(),new,patch,old,new)
    else:
     # Before ELF is embedded in exact original patch.
     p=(base/'r27a/fixtures/forward.pzp').read_bytes();sz,_,n=struct.unpack_from('<3I',p,8);old=p[88+16*n:88+16*n+sz];new=(base/'r27a/fixtures/v2.elf').read_bytes()
     await author_flow('pz_author',(base/'r27a/fixtures/v2.pzs').read_bytes(),new,p,old,new)
     b=(base/'r24b/app/byteaudit-v2').read_bytes();d=json.loads((base/'r24b/app/byteaudit-v2.json').read_text())
     x=await call('pz_contract');check('legacy PZ-BGF contract',x['schema']['properties']['version']['enum']==['PZ-BGF/1'] and x['receiver']=='R24-A native pz-decode')
     x=await call('pz_validate',{'manifest':d});check('legacy PZ-BGF validate',x['sha256']==sha(b) and not x['executed'])
     x=await call('pz_save',{'manifest':d,'sha256':sha(b)});p=out/(sha(b)+'.elf');check('legacy PZ-BGF save',p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==0o600 and not x['executed']);p.unlink()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--dist',type=Path,required=True);p.add_argument('--verifier',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();main(a.dist.resolve(),a.verifier.resolve(),a.report.resolve())
