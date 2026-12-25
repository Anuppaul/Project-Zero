"""Independent gateway, optional host protocol, and observed regression acceptance."""
import asyncio,base64,csv,hashlib,importlib.util,json,os,pathlib,shutil,signal,stat,subprocess as sp,sys,tempfile,time
from layout import R,ROOT,C,TOOLS,layout
import host_gate,author
from transport import frame
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
rows=[]
def ok(name):rows.append((name,'PASS'))
def sha(b):return hashlib.sha256(b).hexdigest()
def publish(p):
 fd=os.open(p,os.O_DIRECTORY);assert fd==3
 try:
  for cmd,b in [('stage',C.bundle()[0]),('publish',b'')]:
   r=sp.run([ROOT/'r28b/dbes-deploy',cmd],input=b,pass_fds=(fd,),capture_output=True,timeout=35);assert r.returncode==0,r
 finally:os.close(fd)
def native(p,cmd,data=b'',out=None,exe=R/'dbes-host-gate',prefix=(),argv=None):
 fd=os.open(p,os.O_DIRECTORY);fds=[fd]
 if out is not None:fds.append(os.open(out,os.O_DIRECTORY))
 try:return sp.run([*prefix,exe,*(argv if argv is not None else [cmd,*map(str,fds)])],input=data,pass_fds=tuple(fds),capture_output=True,timeout=15)
 finally:
  for f in fds:os.close(f)
def check(r,want=b'',code=0):
 assert (r.returncode,r.stdout,r.stderr)==(code,want,b''),(r.returncode,r.stdout[:80],r.stderr[:160],code)
def refuse(p,cmd,b=b'',out=None):check(native(p,cmd,b,out),code=1)
def mutate(b,i):return b[:i]+bytes([b[i]^1])+b[i+1:]
def stopped(p,exe,point,data,tool):
 fd=os.open(p,os.O_DIRECTORY)
 with tempfile.TemporaryFile() as inp:
  inp.write(data);inp.seek(0)
  child=sp.Popen([exe,'inspect',str(fd)],stdin=inp,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(fd,))
  try:
   end=time.monotonic()+10
   while time.monotonic()<end:
    pid,st=os.waitpid(child.pid,os.WUNTRACED|os.WNOHANG)
    if pid:assert os.WIFSTOPPED(st);break
    time.sleep(.005)
   else:raise AssertionError('not stopped')
   b=tool.read_bytes();tool.write_bytes(mutate(b,0))
   try:child.send_signal(signal.SIGCONT);o,e=child.communicate(timeout=10);return child.returncode,o,e
   finally:tool.write_bytes(b)
  finally:
   if child.poll() is None:child.kill();child.wait()
   child.stdout.close();child.stderr.close();os.close(fd)
def manifest(b):return dict(version='PZ-BGF/1',target='linux-x86_64-elf',size=len(b),records=['h'+b.hex()])
def result(r):
 if r.isError:return None
 return r.structuredContent if r.structuredContent is not None else json.loads(r.content[0].text)
async def mcp(p,out):
 b=(p/'r27a/fixtures/v2.elf').read_bytes();old=(ROOT/'r27a/fixtures/v1.elf').read_bytes();token=base64.b64encode(b).decode();m=manifest(b)
 params=StdioServerParameters(command=sys.executable,args=[str(R/'server.py'),'--candidate',str(p),'--out',str(out)],env={'PYTHONDONTWRITEBYTECODE':'1'})
 async with stdio_client(params) as (rx,tx):
  async with ClientSession(rx,tx) as s:
   await s.initialize();tools=await s.list_tools();assert {x.name for x in tools.tools}=={'pz_contract','pz_validate','pz_save','pz_author_contract','pz_author_build','pz_author_validate','pz_author_repair','pz_author_save'};ok('actual-mcp-8-tools')
   async def call(n,a={}):return result(await s.call_tool(n,a))
   assert (await call('pz_contract'))['receiver']=='R24-A native pz-decode';ok('legacy-contract')
   assert (await call('pz_author_contract'))['catalog_sha256']==author.CATALOG_PIN;ok('author-contract')
   assert (await call('pz_validate',{'manifest':m}))['sha256']==sha(b);ok('legacy-validate')
   assert (await call('pz_author_validate',{'image_b64':token}))['sha256']==sha(b);ok('author-validate')
   r=await call('pz_author_build',{'request_b64':base64.b64encode((p/'r27a/fixtures/v2.pzs').read_bytes()).decode()});assert base64.b64decode(r['image_b64'])==b;ok('author-build')
   r=await call('pz_author_repair',{'patch_b64':base64.b64encode((p/'r27a/fixtures/forward.pzp').read_bytes()).decode(),'before_sha256':sha(old),'after_sha256':sha(b)});assert base64.b64decode(r['image_b64'])==b;ok('author-repair')
   t=await call('pz_save',{'manifest':m,'sha256':sha(b)});q=pathlib.Path(t['path']);assert q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600;ok('legacy-save')
   assert await call('pz_save',{'manifest':m,'sha256':sha(b)}) is None;ok('legacy-no-replace')
   q.unlink();t=await call('pz_author_save',{'image_b64':token,'sha256':sha(b)});q=pathlib.Path(t['path']);assert q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600;ok('author-save')
   t=await call('pz_author_save',{'image_b64':token,'sha256':sha(b)});assert not t['ok'];ok('author-no-replace')
   # Replace legacy receiver after actual server initialized: hardened server refuses.
   d=p/TOOLS['decode'];orig=d.read_bytes();marker=out/'ran';d.write_bytes(('#!/bin/sh\nprintf wrong > "'+str(marker)+'"\nexit 1\n').encode())
   try:
    assert await call('pz_validate',{'manifest':m}) is None and not marker.exists();ok('live-mcp-receiver-replacement-refused')
   finally:d.write_bytes(orig)
   assert (await call('pz_validate',{'manifest':m}))['sha256']==sha(b);ok('live-mcp-recovery')
def main():
 with tempfile.TemporaryDirectory() as td:
  base=pathlib.Path(td);parent=base/'parent';parent.mkdir(mode=0o700);publish(parent);p=parent/C.DEST
  out=base/'out';out.mkdir(mode=0o700)
  b=(p/'r27a/fixtures/v2.elf').read_bytes();patch=(p/'r27a/fixtures/forward.pzp').read_bytes();req=(p/'r27a/fixtures/v2.pzs').read_bytes();wire=frame(manifest(b))
  expected=sp.run([p/TOOLS['core'],'inspect'],input=b,capture_output=True,check=True).stdout
  check(native(p,'inspect',b),expected);ok('native-inspect-exact')
  check(native(p,'patch',patch),b);ok('native-patch-exact')
  check(native(p,'build',req),b);ok('native-sdk-exact')
  for cmd in ('receive','decode'):
   check(native(p,cmd,wire,out));q=out/'candidate';assert q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600;ok('native-'+cmd+'-exact')
   r=native(p,cmd,wire,out);assert r.returncode!=0 and q.read_bytes()==b;q.unlink();ok('native-'+cmd+'-no-replace')
  for argv in ([],['inspect'],['inspect','0'],['inspect','03'],['inspect','-3'],['inspect','2147483648'],['inspect','x'],['inspect','999999'],['inspect','3','4'],['receive','3'],['other','3']):
   check(native(p,'',argv=argv),code=1);ok('invalid-argv-'+str(argv))
  p.chmod(0o755);refuse(p,'inspect',b);p.chmod(0o700);ok('unsafe-root-mode')
  out.chmod(0o755);refuse(p,'receive',wire,out);out.chmod(0o700);ok('unsafe-output-mode')
  refuse(p,'receive',wire,p);assert not (p/'candidate').exists();ok('output-candidate-root-alias-refused')
  for cmd,tool,data in [('inspect','core',b),('build','sdk',req),('decode','decode',wire)]:
   f=p/TOOLS[tool];orig=f.read_bytes();o=out if cmd=='decode' else None
   for i in (0,len(orig)//2,len(orig)-1):
    f.write_bytes(mutate(orig,i));refuse(p,cmd,data,o);f.write_bytes(orig);ok(tool+'-byte-'+str(i))
   f.chmod(0o644);refuse(p,cmd,data,o);f.chmod(0o755);ok(tool+'-mode')
   f.unlink();refuse(p,cmd,data,o);f.write_bytes(orig);f.chmod(0o755);ok(tool+'-missing')
   f.unlink();f.symlink_to('/dev/null');refuse(p,cmd,data,o);f.unlink();f.write_bytes(orig);f.chmod(0o755);ok(tool+'-symlink')
   q=base/'link';os.link(f,q);refuse(p,cmd,data,o);q.unlink();ok(tool+'-hardlink')
   f.unlink();os.mkfifo(f,0o755);refuse(p,cmd,data,o);f.unlink();f.write_bytes(orig);f.chmod(0o755);ok(tool+'-fifo')
  f=p/TOOLS['core'];orig=f.read_bytes()
  for point in ('before-read','after-seal'):
   probe=base/point;probe.write_bytes(layout(point));probe.chmod(0o755)
   r=stopped(p,probe,point,b,f)
   assert r==((1,b'',b'') if point=='before-read' else (0,expected,b'')),r;ok('real-stop-'+point)
  # Native gateway does not require /proc or shared libs (only host adapter does).
  jail=base/'jail';jail.mkdir();shutil.copy2(R/'dbes-host-gate',jail/'gate')
  check(native(p,'inspect',b,exe='/gate',prefix=('unshare','-Urnpf','--kill-child','chroot',str(jail))),expected);ok('native-gate-chroot')
  check(native(p,'build',req,exe='/gate',prefix=('unshare','-Urnpf','--kill-child','chroot',str(jail))),b);ok('native-sdk-chroot')
  # Reproduce actual legacy receiver weakness in disposable candidate (benign shell marker).
  spec=importlib.util.spec_from_file_location('legacy_observation',p/'r24b/server.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);old.server(out)
  f=p/TOOLS['decode'];orig=f.read_bytes();marker=out/'legacy-ran'
  f.write_bytes(('#!/bin/sh\nprintf marker > "'+str(marker)+'"\nexit 1\n').encode())
  try:
   try:old.decoded(manifest(b),out/'candidate')
   except ValueError:pass
   assert marker.read_bytes()==b'marker';ok('legacy-startup-only-pin-gap-reproduced')
   marker.unlink();r=host_gate.run(p,'decode',wire,out);assert r.returncode==1 and not marker.exists();ok('sealed-gate-blocks-legacy-substitution')
  finally:f.write_bytes(orig)
  # Gateway itself is independently pinned by host and executed from sealed snapshot.
  g=base/'gate-copy';g.write_bytes((R/'dbes-host-gate').read_bytes());oldgate=host_gate.GATE;host_gate.GATE=g
  try:
   g.write_bytes(mutate(g.read_bytes(),0))
   try:host_gate.run(p,'inspect',b)
   except host_gate.GateError:ok('host-gateway-digest-refusal')
   else:raise AssertionError('gate accepted tamper')
  finally:host_gate.GATE=oldgate
  # Actual CLI, no site packages or source checkout imports.
  def cli(args,code=0):
   r=sp.run([sys.executable,'-BS',R/'author.py','--candidate',p,*map(str,args)],cwd=base,capture_output=True,timeout=20);assert r.returncode==code and not r.stderr,(r.returncode,r.stderr);return json.loads(r.stdout)
  assert cli(['contract'])['catalog_sha256']==author.CATALOG_PIN;ok('cli-contract')
  assert cli(['build',p/'r27a/fixtures/v2.pzs'])['sha256']==sha(b);ok('cli-build')
  assert cli(['validate',p/'r27a/fixtures/v2.elf'])['sha256']==sha(b);ok('cli-validate')
  assert cli(['repair',p/'r27a/fixtures/forward.pzp','--before',sha((ROOT/'r27a/fixtures/v1.elf').read_bytes()),'--after',sha(b)])['sha256']==sha(b);ok('cli-repair')
  q=pathlib.Path(cli(['save',p/'r27a/fixtures/v2.elf','--sha256',sha(b),'--out',out])['path']);assert q.read_bytes()==b and stat.S_IMODE(q.stat().st_mode)==0o600;q.unlink();ok('cli-save')
  asyncio.run(mcp(p,out))
  # Check original complete tree after tests, remove external adapter import bytecode only.
  for cache in p.rglob('__pycache__'):shutil.rmtree(cache)
  v=C.load('r28a/verify_release.py','_v');f,ds,_=v.check_archive(C.bundle()[0],C.CHASH);v.check_tree(p,f,ds);ok('candidate-exact-after-tests')
 with (pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'run/cases.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['case','result']);w.writerows(rows)
 print(len(rows),'host-gate security/compatibility case groups passed')
if __name__=='__main__':main()
