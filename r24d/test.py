"""End-to-end actual R27-A MCP and live X11 test; reviewed execution authorized separately."""
import asyncio,csv,hashlib,importlib.util,json,os,stat,subprocess as sp,sys,tempfile,base64,struct
from pathlib import Path
from layout import evidence,R
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
spec=importlib.util.spec_from_file_location('legacy_client',R.parent/'r24b/client.py');legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode()
def main(dest,screenshot):
 rows=[]
 def ok(label,kind):rows.append((label,kind,'PASS'))
 fs=evidence()
 for n,b in fs.items():assert (R/'fixtures'/n).read_bytes()==b;ok('exact literal fixture '+n,'external layout oracle')
 old,new=fs['v1.elf'],fs['v2.elf'];h1,h2=sha(old),sha(new)
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);out=t/'artifacts';out.mkdir(mode=0o700);jail=t/'jail';jail.mkdir(mode=0o700)
  def gui(v1,v2,label):
   report=t/(label+'.txt')
   r=sp.run(['unshare','-Urn',sys.executable,R/'gui_test.py',str(v1),str(v2),str(report)],capture_output=True,timeout=45)
   assert r.returncode==0,(r.stdout.decode(),r.stderr.decode())
   for line in report.read_text().splitlines():ok(label+': '+line,'actual Xorg/XTest in private network namespace, native chroot')
   if v2!='-':
    image=report.with_suffix('.png').read_bytes();assert image[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack_from('>II',image,16)==(540,360);Path(screenshot).write_bytes(image)
  async def flow():
   params=StdioServerParameters(command=sys.executable,args=[str(R.parent/'r27a/server.py'),'--out',str(out)])
   async with stdio_client(params) as (read,write):
    async with ClientSession(read,write) as s:
     await s.initialize();ok('actual MCP SDK initialize','R27-A MCP')
     async def call(name,args):return legacy.result(await s.call_tool('pz_author_'+name,args))
     async def result(label,name,args,want):
      d=await call(name,args);assert d['ok'] and not d['executed'] and d['sha256']==sha(want) and d['inspection']['status']==0,d
      if name!='save':assert d['image_b64']==b64(want) and not d['saved']
      ok(label,'R27-A MCP/native');return d
     contract=await call('contract',{});assert contract['version']=='PZ-AUTHOR/1' and len(contract['catalog_entries'])==11;ok('fixed catalog and authoring protocol','R27-A MCP')
     await result('native GUI v1 build and strict inspect','build',{'request_b64':b64(fs['v1.pzs'])},old)
     assert not list(out.iterdir());ok('build no implicit save','filesystem oracle')
     d=await result('explicit original GUI save','save',{'image_b64':b64(old),'sha256':h1},old)
     p=Path(d['path']);assert p.read_bytes()==old and stat.S_IMODE(p.stat().st_mode)==0o600
     v1=jail/'v1';v1.write_bytes(p.read_bytes());v1.chmod(0o700)
     # Actual GUI defect before explicit native patch; authorize execution only in separate chroot.
     gui(v1,'-','before repair')
     await result('native digest-bound GUI reset repair','repair',{'patch_b64':b64(fs['forward.pzp']),'before_sha256':h1,'after_sha256':h2},new)
     await result('independent v2 SDK build matches native repair','build',{'request_b64':b64(fs['v2.pzs'])},new)
     await result('native exact inverse maintenance','repair',{'patch_b64':b64(fs['reverse.pzp']),'before_sha256':h2,'after_sha256':h1},old)
     assert set(out.iterdir())=={p};ok('repair and inverse do not publish','filesystem oracle')
     d=await result('explicit repaired GUI save','save',{'image_b64':b64(new),'sha256':h2},new)
     q=Path(d['path']);assert q.read_bytes()==new and stat.S_IMODE(q.stat().st_mode)==0o600
     d=await call('save',{'image_b64':b64(new),'sha256':h2});assert not d['ok'] and d['phase']=='save';ok('duplicate save refused','R27-A MCP')
     v2=jail/'v2';v2.write_bytes(q.read_bytes());v2.chmod(0o700)
     gui(v1,v2,'after repair')
     assert {f.name for f in jail.iterdir()}=={'v1','v2'};ok('native GUI chroot contains only reviewed executables','filesystem oracle')
     assert stat.S_IMODE(p.stat().st_mode)==stat.S_IMODE(q.stat().st_mode)==0o600;ok('published originals stay non-executable','filesystem oracle')
     # Native input failure cases without a display. Malformed cookie fails before connection setup.
     for label,args,inp,code in [('missing argument',[],b'',1),('relative socket path',['bad'],b'',1),('short cookie',['fd'],b'x',1),('oversized cookie',['fd'],b'x'*17,1),('unavailable connected descriptor',['fd'],b'',3),('nonexistent absolute socket path',['/tmp/nonexistent-pz-display'],b'',3)]:
      r=sp.run([v2,*args],input=inp,capture_output=True,timeout=5);assert (r.returncode,r.stdout,r.stderr)==(code,b'',b''),(label,r);ok(label,'native input refusal')
  asyncio.run(flow())
 with open(dest,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(*sys.argv[1:])
