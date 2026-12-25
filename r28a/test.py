"""Actual candidate extraction, complete independent verification and clean deployment smoke."""
import asyncio,base64,csv,hashlib,io,json,os,random,shutil,stat,struct,subprocess as sp,sys,tarfile,tempfile
from pathlib import Path
from pack import R,ROOT,NAME,ARCHIVE,build,compressed,tar_bytes,jsonbytes,sha
from verify_release import check_archive,check_tree,Invalid
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
PIN='b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c'
def receipt(b):
 h=14695981039346656037
 for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
 return struct.pack('<QQ',len(b),h)+b
def main(dest):
 rows=[]
 def ok(label,kind='candidate native clean deployment'):rows.append((label,kind,'PASS'))
 def refused(label,fn):
  try:fn()
  except Invalid:ok(label,'independent verifier negative')
  else:raise AssertionError(label+' accepted')
 archive,summary,expected=build();a=R/'dist'/ARCHIVE;assert a.read_bytes()==archive and json.loads((R/'dist/release.json').read_text())==summary
 assert build()[0]==archive;ok('two deterministic archive rebuilds match frozen candidate','external packer')
 pin=summary['archive_sha256'];files,ds,m=check_archive(archive,pin);assert files==expected
 ok('independent strict USTAR and manifest verification','independent verifier')
 for p,(data,mode) in sorted(files.items()):assert (data,mode)==expected[p];ok('exact payload '+p,'independent archive byte/mode oracle')
 assert m['totals']['native']['files']==18 and summary['file_count']==89;ok('native and separate dependency-size inventory','manifest oracle')
 refused('wrong independent archive pin',lambda:check_archive(archive,'0'*64))
 tampered=bytearray(archive);tampered[len(tampered)//2]^=1
 refused('archive bit flip under retained pin',lambda:check_archive(bytes(tampered),pin))
 refused('truncated archive under retained pin',lambda:check_archive(archive[:-1],pin))
 refused('repinned malformed gzip',lambda:check_archive(b'bad',sha(b'bad')))
 def repin(label,mut):
  bad=compressed(tar_bytes(mut));refused(label,lambda:check_archive(bad,sha(bad)))
 mut=files.copy();p='r25g/pz-core';b,mode=mut[p];mut[p]=(b[:-1]+bytes([b[-1]^1]),mode);repin('repinned changed file fails manifest',mut)
 mut=files.copy();mut[p]=(mut[p][0],0o644);repin('repinned changed executable mode',mut)
 mut=files.copy();mut['extra']=(b'bad',0o644);repin('repinned unexpected file',mut)
 mut=files.copy();del mut[p];repin('repinned missing file',mut)
 mut=files.copy();mut['../escape']=(b'x',0o644);repin('repinned path traversal',mut)
 mut=files.copy();mut['LICENSE']=(mut['LICENSE'][0],0o755);repin('repinned executable documentation',mut)
 mut=files.copy();mut['SHA256SUMS']=(b'bad',0o644);repin('repinned checksum index tamper',mut)
 mut=files.copy();d=json.loads(mut['MANIFEST.json'][0]);d['totals']['native']['bytes']+=1;mut['MANIFEST.json']=(jsonbytes(d),0o644);repin('repinned manifest total mismatch',mut)
 # Malicious structural headers supplied under independent synthetic pins: symlink, duplicate, trailing record.
 raw=tar_bytes(files)
 def special(label,typ,name):
  out=io.BytesIO()
  with tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as t:
   with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as old:
    for member in old:
     t.addfile(member,old.extractfile(member) if member.isfile() else None)
   x=tarfile.TarInfo(name);x.type=typ;x.mode=0o644;x.linkname='elsewhere' if typ==tarfile.SYMTYPE else '';t.addfile(x)
  bad=compressed(out.getvalue());refused(label,lambda:check_archive(bad,sha(bad)))
 special('repinned symlink member',tarfile.SYMTYPE,NAME+'/symlink')
 special('repinned duplicate member',tarfile.REGTYPE,NAME+'/LICENSE')
 bad=compressed(raw+b'\0'*10240);refused('repinned trailing tar record',lambda:check_archive(bad,sha(bad)))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);private=t/'install';private.mkdir(mode=0o700)
  sp.run(['tar','-xzf',a,'-C',private,'--no-same-owner','--same-permissions'],check=True,capture_output=True)
  root=private/NAME;check_tree(root,files,ds);ok('standard tar clean extraction exact tree','installed tree verifier')
  p=sp.run(['sha256sum','-c','SHA256SUMS'],cwd=root,capture_output=True);assert p.returncode==0;ok('installed independent sha256sum replay','clean deployment')
  target=root/'r25g/pz-core';original=target.read_bytes()
  target.chmod(0o644);refused('installed mode tamper',lambda:check_tree(root,files,ds));target.chmod(0o755)
  target.write_bytes(original[:-1]+bytes([original[-1]^1]));refused('installed byte tamper',lambda:check_tree(root,files,ds));target.write_bytes(original)
  (root/'extra').write_bytes(b'x');refused('installed unexpected files',lambda:check_tree(root,files,ds));(root/'extra').unlink()
  target.unlink();refused('installed missing file',lambda:check_tree(root,files,ds));target.symlink_to('/dev/null');refused('installed symlink replacement',lambda:check_tree(root,files,ds));target.unlink();target.write_bytes(original);target.chmod(0o755)
  check_tree(root,files,ds)
  # Only copied extracted bytes in dedicated disposable namespace/chroot. No repository, shared libs or procfs in root.
  jail=t/'jail';shutil.copytree(root,jail);(jail/'work').mkdir(mode=0o700)
  def iso(path,args=(),data=b'',fds=()):
   return sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/'+path,*args],input=data,capture_output=True,pass_fds=tuple(fds),timeout=20)
  def expect(label,path,args=(),data=b'',want=b'',code=0,fds=()):
   p=iso(path,args,data,fds);assert (p.returncode,p.stdout,p.stderr)==(code,want,b''),(label,p.returncode,p.stdout[:200],p.stderr[:200]);ok(label)
  f=lambda n:(root/n).read_bytes()
  p=iso('r25g/pz-core',['version']);assert p.returncode==0 and b'1.0.0-lab' in p.stdout;ok('native Core version isolated')
  p=iso('r25g/pz-core',['catalog']);assert p.returncode==0 and json.loads(p.stdout)==json.loads(f('r25g/manifest.json'));ok('native Core catalog matches packaged manifest')
  expect('native Core represented flow build','r25g/pz-core',['build'],f('r25g/fixtures/forward.pzir'),f('r25g/fixtures/streamdigest-v2.elf'))
  for b in (b'',b'package test\x00\xff'):
   expect('packaged StreamDigest '+str(len(b)),'r25g/fixtures/streamdigest-v2.elf',data=b,want=hashlib.sha256(b).digest())
  p=iso('r25g/pz-core',['inspect'],f('r27a/fixtures/v2.elf'));assert p.returncode==0 and p.stdout[:8]==b'PZINSP01';ok('native strict inspect')
  for pz,elf in [('r26b/fixtures/relay.pzs','r26b/fixtures/relay.elf'),('r26c/fixtures/mirror.pzs','r26c/fixtures/mirror.elf'),('r27a/fixtures/v2.pzs','r27a/fixtures/v2.elf'),('r24d/fixtures/v2.pzs','r24d/fixtures/v2.elf')]:
   expect('native selector exact '+elf,'r26a/pz-sdk',[PIN],f(pz),f(elf))
  oldpin=sha(f('r26a/fixtures/catalog.pzc'))
  expect('native selector backward catalog compatibility','r26a/pz-sdk',[oldpin],f('r26a/fixtures/v10.pzs'),f('r26a/fixtures/v10.elf'))
  expect('native selector wrong pin rejected','r26a/pz-sdk',['0'*64],f('r27a/fixtures/v2.pzs'),b'',4)
  expect('packaged native ByteTally','r27a/fixtures/v2.elf',data=b'A\n\x00\rB\n',want=struct.pack('<QQ',6,2))
  expect('packaged native ByteAudit','r24b/app/byteaudit-v2',data=b'A\n\x00\xff\r',want=b'bytes=5\nlf=1\nnul=1\nhigh=1\ncr=1\n')
  expect('packaged native LogCount','r24a/app/logcount-v2',data=b'INFO a\nWARN b\nERROR c\nDEBUG d\nother',want=b'info=1\nwarn=1\nerror=1\ndebug=1\nother=1\n')
  # Actual bounded relay uses explicit inherited regular descriptors.
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as dst:
   src.write(b'0123456789');src.flush();src.seek(0);dst.write(b'abcdefghij');dst.flush()
   request=struct.pack('<8s6I2Q',b'PZIOREQ1',2,src.fileno(),dst.fileno(),4,100,0,2,3)
   expect('packaged NativeRelay positioned data','r26b/fixtures/relay.elf',data=request,want=struct.pack('<Q',4),fds=[src.fileno(),dst.fileno()])
   assert os.pread(dst.fileno(),10,0)==b'abc2345hij';ok('actual relay output bytes','independent OS oracle')
  for n in ('source','dest'):(jail/'work'/n).mkdir(mode=0o700)
  expect('packaged NoteVault put','r24c/app/notevault-v2',['/sdk/bin','/work/source','put','1','42','package note'])
  expect('packaged NoteVault historical read','r24c/app/notevault-v2',['/sdk/bin','/work/source','get','1','42'],want=b'package note')
  for v,g in [(0,1),(1,2)]:
   args=['/sdk/bin/store-get','/sdk/bin/local-exchange','/sdk/bin/store-commit',f'/sdk/lib/network-sdk-v1.{v}.bin','/work/source','/work/dest']
   data=struct.pack('<8sQQQ',b'PZMIRR01',1,g,42)
   expect('packaged NoteMirror local v1.'+str(v),'r26c/fixtures/mirror.elf',args,data,receipt(b'package note'))
  expect('packaged destination historical read','sdk/bin/store-get',['/work/dest'],struct.pack('<QQ',1,42),b'package note')
  expect('packaged store-check','sdk/bin/store-check',['/work/dest'])
  p=iso('sdk/bin/store-snapshot',['/work/dest']);assert p.returncode==0 and p.stdout[:16]==b'PZTV1\0\0\0'+struct.pack('<Q',2);ok('packaged store-snapshot actual journal')
  (jail/'work/dest/.pz-txn-pending').write_bytes(b'torn')
  expect('packaged store-recover','sdk/bin/store-recover',['/work/dest']);assert not (jail/'work/dest/.pz-txn-pending').exists()
  # Actual packaged direct CLI launched without source checkout/site packages.
  host_out=t/'host-artifacts';host_out.mkdir(mode=0o700);env=dict(os.environ,PYTHONPATH='',PYTHONDONTWRITEBYTECODE='1')
  def cli(args,code=0):
   p=sp.run([sys.executable,'-BS',root/'r27a/author.py',*map(str,args)],cwd=t,env=env,capture_output=True,timeout=20)
   assert p.returncode==code and not p.stderr,(p.stdout[:300],p.stderr[:300]);return json.loads(p.stdout)
  d=cli(['contract']);assert d['catalog_sha256']==PIN and base64.b64decode(d['catalog_b64'])==f('r26b/fixtures/services.pzc');ok('packaged direct CLI exact contract','host clean deployment')
  d=cli(['build',root/'r27a/fixtures/v1.pzs']);h1=d['sha256'];h2=sha(f('r27a/fixtures/v2.elf'));assert d['ok'] and not d['saved'];ok('packaged direct CLI build original','host clean deployment')
  d=cli(['repair',root/'r27a/fixtures/forward.pzp','--before',h1,'--after',h2]);assert base64.b64decode(d['image_b64'])==f('r27a/fixtures/v2.elf') and not d['saved'];ok('packaged direct CLI repair exact','host clean deployment')
  assert not list(host_out.iterdir())
  d=cli(['save',root/'r27a/fixtures/v2.elf','--sha256',h2,'--out',host_out]);assert Path(d['path']).read_bytes()==f('r27a/fixtures/v2.elf') and (Path(d['path']).stat().st_mode&0o777)==0o600;ok('packaged direct CLI native receiver explicit save','host clean deployment')
  async def mcp():
   out=t/'mcp-artifacts';out.mkdir(mode=0o700)
   params=StdioServerParameters(command=sys.executable,args=['-B',str(root/'r27a/server.py'),'--out',str(out)],env=env,cwd=str(t))
   async with stdio_client(params) as (read,write):
    async with ClientSession(read,write) as s:
     await s.initialize();names={x.name for x in (await s.list_tools()).tools};assert len(names)==8 and 'pz_save' in names;ok('packaged actual MCP legacy+new handshake','host clean deployment')
     async def call(n,args):
      d=await s.call_tool(n,args);assert not d.isError,d;return d.structuredContent if d.structuredContent is not None else json.loads(d.content[0].text)
     d=await call('pz_author_build',{'request_b64':base64.b64encode(f('r24d/fixtures/v2.pzs')).decode()});assert d['ok'] and base64.b64decode(d['image_b64'])==f('r24d/fixtures/v2.elf');ok('packaged actual MCP GUI build','host clean deployment')
     d=await call('pz_author_save',{'image_b64':d['image_b64'],'sha256':d['sha256']});assert d['saved'] and not d['executed'] and Path(d['path']).read_bytes()==f('r24d/fixtures/v2.elf');ok('packaged actual MCP GUI explicit save','host clean deployment')
  asyncio.run(mcp())
  # GUI test from exact extracted artifact bytes; reused previous external test harness.
  demo=t/'gui';demo.mkdir();p=iso('r26a/pz-sdk',[PIN],f('r24d/fixtures/v1.pzs'));assert p.returncode==0
  (demo/'v1').write_bytes(p.stdout);(demo/'v2').write_bytes(f('r24d/fixtures/v2.elf'))
  for n in ('v1','v2'):(demo/n).chmod(0o700)
  report=t/'gui.txt'
  p=sp.run(['unshare','-Urn',sys.executable,ROOT/'r24d/gui_test.py',demo/'v1',demo/'v2',report],capture_output=True,timeout=45)
  assert p.returncode==0,(p.stdout.decode(),p.stderr.decode())
  for line in report.read_text().splitlines():ok('packaged GUI: '+line,'actual Xorg/XTest native chroot')
  # Installed payload stays unchanged; no implicit compiler/library/procfs in the disposable runtime.
  check_tree(root,files,ds);ok('installed candidate remains exact after host/native use','installed tree verifier')
 with open(dest,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(sys.argv[1])
