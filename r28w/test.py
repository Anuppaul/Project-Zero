"""External native-installed MCP authoring, reviewed execution and independent oracle."""
import asyncio,base64,csv,hashlib,json,os,pathlib,shutil,stat,subprocess as sp,sys
from layout import evidence,CAT_PIN,BASE,sha
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
if not __debug__:raise RuntimeError('assertions required')
ROWS=[]
def check(label,truth=True):assert truth,label;ROWS.append(label);print(label,flush=True)
def b64(b):return base64.b64encode(b).decode()
async def author(base,out):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 kit=base/'administrative/project-zero-dbes-host-launch-kit-1.1.0-lab.1-linux-x86_64/launch/host_launch.py'
 args=['-I','-B',str(kit),'--overlay-parent',str(base/'administrative'),'mcp','--control',str(base/'administrative'),'--parent',str(base/'managed'),'--anchor',str(base/'anchor'),'--out',str(out)]
 old=(BASE/'v6.elf').read_bytes();new=(R/'fixtures/v7.elf').read_bytes()
 async with stdio_client(StdioServerParameters(command=sys.executable,args=args)) as (rd,wr):
  async with ClientSession(rd,wr) as s:
   await s.initialize();tools=await s.list_tools();check('installed MCP exact ten tools',{x.name for x in tools.tools}=={f'pz_author{v}_{n}' for v in ('','_v2') for n in ('contract','build','validate','repair','save')})
   async def call(n,a={}):
    x=await s.call_tool('pz_author_'+n,a);assert not x.isError,(n,x);return x.structuredContent or json.loads(x.content[0].text)
   x=await call('contract');check('installed exact v1 catalog and signed lab authority',x['catalog_sha256']==CAT_PIN and len(x['catalog_entries'])==11 and x['authority_snapshot_sha256']==json.loads((base/'context.json').read_text())['authority_snapshot_sha256'])
   for label,req,elf in [('frozen v6',BASE/'v6.pzs',old),('new v7',R/'fixtures/v7.pzs',new),('shared native helper',R/'fixtures/progress.pzs',(R/'fixtures/progress.elf').read_bytes())]:
    x=await call('build',{'request_b64':b64(req.read_bytes())});check(label+' native build exact',x['ok'] and x['image_b64']==b64(elf) and x['sha256']==sha(elf) and not x['executed'] and not x['saved'])
    x=await call('validate',{'image_b64':b64(elf)});check(label+' native strict validation',x['ok'] and x['sha256']==sha(elf) and not x['executed'])
   for label,before,after,name in [('forward',old,new,'forward.pzp'),('reverse',new,old,'reverse.pzp')]:
    a={'patch_b64':b64((R/'fixtures'/name).read_bytes()),'before_sha256':sha(before),'after_sha256':sha(after)}
    x=await call('repair',a);check(label+' native repair exact',x['ok'] and x['image_b64']==b64(after) and not x['executed'] and not x['saved'])
    x=await call('repair',dict(a,after_sha256='0'*64));check(label+' wrong expected digest refused',not x['ok'])
   check('no implicit publication',not list(out.iterdir()))
   for label,elf in [('v6',old),('v7',new),('progress',(R/'fixtures/progress.elf').read_bytes())]:
    a={'image_b64':b64(elf),'sha256':sha(elf)}
    x=await call('save',a);q=out/(sha(elf)+'.elf');check(label+' explicit exact nonexecutable save',x['ok'] and x['saved'] and not x['executed'] and pathlib.Path(x['path'])==q and q.read_bytes()==elf and stat.S_IMODE(q.stat().st_mode)==0o600)
    x=await call('save',a);check(label+' duplicate refused',not x['ok'] and q.read_bytes()==elf)
   x=await call('save',{'image_b64':b64(new),'sha256':'0'*64});check('wrong save digest refused',not x['ok'] and len(list(out.iterdir()))==3)
def main(work,report):
 work.mkdir(mode=0o700,exist_ok=True);report.mkdir(exist_ok=True)
 for n,b in evidence().items():check('independent literal fixture '+n,(R/'fixtures'/n).read_bytes()==b)
 # Validate ELF security shape without relying on the native structural inspector.
 import struct
 elf=(R/'fixtures/v7.elf').read_bytes();ph=[struct.unpack_from('<IIQQQQQQ',elf,64+56*i) for i in range(4)]
 check('static one RX load and NX stack',[(p[0],p[1]) for p in ph]==[(1,5),(0,0),(0,0),(0x6474e551,6)] and ph[0][5]==ph[0][6]==len(elf))
 base=work/'lab'
 if not base.exists():sp.run([sys.executable,'-B',str(ROOT/'r28r/lab_setup.py'),str(base)],check=True,timeout=120)
 out=work/'out';out.mkdir(mode=0o700);asyncio.run(author(base,out))
 jail=work/'jail';jail.mkdir(mode=0o700)
 shutil.copyfile(ROOT/'r24d/fixtures/v1.elf',jail/'v1.elf')
 shutil.copyfile(ROOT/'r28t/fixtures/v4.elf',jail/'v4.elf')
 for n in ('v6','v7','progress'):
  b=(BASE/'v6.elf' if n=='v6' else R/'fixtures'/(n+'.elf')).read_bytes();shutil.copyfile(out/(sha(b)+'.elf'),jail/(n+'.elf'))
 for p in jail.iterdir():p.chmod(0o700)
 check('reviewed execution copies only',sorted(p.name for p in jail.iterdir())==['progress.elf','v1.elf','v4.elf','v6.elf','v7.elf'] and sha((jail/'v7.elf').read_bytes())==sha(elf))
 for label,args,inp,code in [('missing argument',[],b'',1),('relative path',['bad'],b'',1),('short cookie',['fd'],b'x',1),('oversized cookie',['fd'],b'x'*17,1),('missing fd',['fd'],b'',3),('nonexistent socket',['/tmp/nonexistent-pz-display'],b'',3)]:
  z=sp.run(['unshare','-Urn','chroot',str(jail),'/v7.elf',*args],input=inp,capture_output=True,timeout=5);check('native refusal '+label,z.returncode==code and not z.stdout and not z.stderr)
 # Existing mouse/keyboard harnesses are unmodified, labels remain verbatim.
 dest=report/'mouse-compatibility.txt'
 sp.run(['unshare','-Urn',sys.executable,'-B',str(ROOT/'r28t/mouse_compat.py'),str(jail/'v1.elf'),str(jail/'v7.elf'),str(dest)],check=True,timeout=120)
 assert dest.read_bytes()==(ROOT/'r28s/compatibility-gui.txt').read_bytes()
 dest.with_suffix('.png').unlink()
 dest=report/'keyboard-compatibility.txt'
 sp.run(['unshare','-Urn',sys.executable,'-B',str(ROOT/'r28s/gui_test.py'),str(jail/'v7.elf'),str(dest),str(report/'compat-focus.png')],check=True,timeout=120)
 assert dest.read_bytes()==(ROOT/'r28s/gui.txt').read_bytes()
 (report/'compat-focus.png').unlink()
 sp.run(['unshare','-Urn',sys.executable,'-B',str(ROOT/'r28t/gui_test.py'),str(jail/'v7.elf'),str(report/'gui.txt'),str(report/'resize.png'),str(report/'undersized.png')],check=True,timeout=120)
 sp.run(['unshare','-Urn',sys.executable,'-B',str(ROOT/'r28t/peer_test.py'),str(jail/'v7.elf'),str(report/'peer.txt')],check=True,timeout=60)
 # Actual Xorg stall/idle and deterministic deadline/cancel before external local gate.
 sp.run(['unshare','-Urn',sys.executable,'-B',str(ROOT/'r28v/deadline_test.py'),str(jail/'v7.elf'),str(report/'deadline.txt')],check=True,timeout=120)
 sp.run(['unshare','-Urn',sys.executable,'-B',str(ROOT/'r28v/liveness_xorg.py'),str(jail/'v7.elf'),str(report/'liveness.txt')],check=True,timeout=120)
 sp.run(['unshare','-Urn',sys.executable,'-B',str(R/'export_test.py'),str(jail/'v7.elf'),str(report/'export.txt')],check=True,timeout=120)
 # Preserve transport admission and separately record external filesystem gate.
 sp.run(['unshare','-Urn',sys.executable,'-B',str(ROOT/'r28u/transport_test.py'),str(jail/'v7.elf'),str(report/'transport.txt')],check=True,timeout=60)
 outer=os.readlink('/proc/self/ns/mnt')
 local=sp.run(['unshare','-Urnm',sys.executable,'-B',str(ROOT/'r28u/local_test.py'),str(jail/'v4.elf'),str(jail/'v7.elf'),str(report/'local.txt'),str(report/'local.png'),outer],timeout=120)
 path=sp.run(['unshare','-Urn',sys.executable,'-B',str(ROOT/'r28u/path_test.py'),str(jail/'v7.elf'),str(report/'path.txt')],timeout=60)
 gates={}
 for name,process in [('actual_local_Xorg',local),('filesystem_path_peer',path)]:
  assert process.returncode in (0,3),(name,process.returncode)
  f=report/('local.txt' if name=='actual_local_Xorg' else 'path.txt')
  lines=f.read_text().splitlines()
  if process.returncode==3:
   assert len(lines)==1 and lines[0].startswith('BLOCKED: AF_UNIX socket creation errno '),(name,lines)
   gates[name]={'status':'BLOCKED','reason':lines[0],'passing_groups':0}
  else:
   assert lines and all(not l.startswith('BLOCKED') for l in lines)
   gates[name]={'status':'PASS','passing_groups':len(lines)}
 gates['filesystem_gate_complete']=all(gates[n]['status']=='PASS' for n in ('actual_local_Xorg','filesystem_path_peer'))
 (report/'local-gate.json').write_text(json.dumps(gates,indent=2,sort_keys=True)+'\n')
 print('R28-U/R28-W actual filesystem local acceptance:', 'PASS' if gates['filesystem_gate_complete'] else 'BLOCKED',flush=True)
 check('saved originals stay nonexecutable',all(stat.S_IMODE(p.stat().st_mode)==0o600 for p in out.iterdir()))
 (report/'author.txt').write_text('\n'.join(ROWS)+'\n')
 print(len(ROWS),'author/native groups;',len((report/'gui.txt').read_text().splitlines()),'new X11 groups;',len((report/'peer.txt').read_text().splitlines()),'peer groups; 28 mouse and 47 keyboard compatibility groups;',len((report/'transport.txt').read_text().splitlines()),'transport admission groups;',len((report/'deadline.txt').read_text().splitlines()),'deadline/cancel groups;',len((report/'liveness.txt').read_text().splitlines()),'actual Xorg liveness groups;',len((report/'export.txt').read_text().splitlines()),'export sink/progress groups')
if __name__=='__main__':main(*map(lambda a:pathlib.Path(a).resolve(),sys.argv[1:]))
