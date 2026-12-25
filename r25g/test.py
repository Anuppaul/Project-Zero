"""Native Core-only integrated acceptance; no C compilation or benchmarking."""
import csv,hashlib,os,random,struct,subprocess as sp,sys,tempfile,threading,importlib.util
from pathlib import Path
from core_layout import R,PIN,VERSION,manifest_bytes,blobs
from fixtures import evidence,comps,workflow,bgf,lr,pr,ir
sys.path.insert(0,str(R.parent/'r25f'))
from reference import encode,decode
sys.path.pop(0)
N=R/'pz-core'
def digest(b):return hashlib.sha256(b).digest()
def flip(b,i):
 x=bytearray(b);x[i]^=1;return bytes(x)
def alter(b,i,v):
 x=bytearray(b);struct.pack_into('<I',x,i,v);return bytes(x)
def reloc_evidence(req,img):
 n,r=struct.unpack_from('<2I',req,8);off=288;oldk=0;starts=[]
 for i in range(n):
  fs,ms,a,k=struct.unpack_from('<4I',req,32+16*i)
  if k!=oldk:off=(off+4095)&-4096;oldk=k
  off=(off+a-1)&-a;starts.append(off);off+=fs
 rs=[]
 for i in range(r):
  si,so,ti,to,k,res=struct.unpack_from('<6I',req,32+16*n+24*i)
  assert res==0;rs.append((starts[si]+so,starts[ti]+to,k,0))
 return b'PZINS01\0'+struct.pack('<II',len(img),len(rs))+img+b''.join(struct.pack('<4I',*x) for x in rs)
def main(dest):
 rows=[]
 def ok(label,impl='native core + independent expected bytes/behavior'):rows.append((label,impl,'PASS'))
 fs=evidence()
 for k,v in fs.items():assert (R/'fixtures'/k).read_bytes()==v,k;ok('frozen fixture '+k,'independent record oracle')
 a=fs['streamdigest-v1.elf'];b=fs['streamdigest-v2.elf']
 for k in ['forward','reverse']:
  w=(R/'fixtures'/f'{k}.pzir').read_bytes();assert w==encode(fs[k+'.pzf']) and decode(w)==(0,fs[k+'.pzf']);fs[k+'.pzir']=w;ok('frozen representation '+k,'independent byte oracle')
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);jail=t/'jail';jail.mkdir();core=jail/'core';core.write_bytes(N.read_bytes());core.chmod(0o700)
  def iso(args,data=b'',exe='/core'):
   return sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,exe,*args],input=data,capture_output=True,timeout=25,cwd=jail)
  def case(label,args,data,want,code=0):
   p=iso(args,data);assert (p.returncode,p.stdout,p.stderr)==(code,want,b''),(label,args,p.returncode,code,len(p.stdout),len(want),p.stderr)
   ok(label);return p.stdout
  case('version',['version'],b'',VERSION)
  case('catalog',['catalog'],b'',manifest_bytes())
  # Every exposed tool is exercised with only the single bundled executable present.
  req=(R.parent/'r25a/fixtures/hello.pzl').read_bytes();out=(R.parent/'r25a/fixtures/hello.elf').read_bytes()
  case('link1 historical fixture',['link1'],req,out)
  for v,img in [(1,a),(2,b)]:
   req=fs[f'streamdigest-v{v}.pzl']
   case(f'link v{v}',['link'],req,img)
   packet=reloc_evidence(req,img)
   case(f'raw inspect v{v}',['inspect'],img,ir.inspect(img)[1])
   code,report=ir.inspect(packet);assert code==0
   case(f'explicit relocation inspection v{v}',['inspect'],packet,report)
   bad=bytearray(packet);src=struct.unpack_from('<I',packet,16+len(img))[0];bad[16+src]^=1
   code,report=ir.inspect(bytes(bad));assert code==7;case(f'relocation corruption v{v}',['inspect'],bytes(bad),report,7)
  for name,old,new in [('forward',a,b),('reverse',b,a)]:
   case(name+' patch',['patch'],fs[name+'.pzp'],new)
   case(name+' encode request',['encode'],fs[name+'.pzf'],fs[name+'.pzir'])
   case(name+' decode request',['decode'],fs[name+'.pzir'],fs[name+'.pzf'])
   case(name+' raw workflow',['flow'],fs[name+'.pzf'],new)
   case(name+' represented workflow',['build'],fs[name+'.pzir'],new)
   case(name+' output representation',['decode'],encode(new),new)
   assert not (jail/'.pzflow-received').exists()
  case('receiver fresh path',['receive','/received'],fs['v2.pzb'],b'');assert (jail/'received').read_bytes()==b and (jail/'received').stat().st_mode&0o777==0o600;ok('receiver exact bytes/mode','isolated')
  case('receiver rejects existing',['receive','/received'],fs['v2.pzb'],b'',3);assert (jail/'received').read_bytes()==b;(jail/'received').unlink()
  (jail/'received').symlink_to('/core');case('receiver rejects symlink',['receive','/received'],fs['v2.pzb'],b'',3);assert (jail/'received').is_symlink();(jail/'received').unlink()
  # Malformed framing and stage failures; no output or residue.
  for args in [[],[''],['unknown'],['link','extra'],['version','extra'],['encode','extra'],['receive'],['receive','x','y'],['build','x']]:
   case('usage '+str(args),args,b'',b'',1)
  for tool in ['link1','link','patch','decode','flow']:
   case(tool+' malformed',[tool],b'bad',b'',2)
  code,report=ir.inspect(b'bad');case('inspect malformed',['inspect'],b'bad',report,code)
  case('receive malformed',['receive','/received'],b'bad',b'',2);assert not (jail/'received').exists()
  raw=fs['forward.pzf'];rep=fs['forward.pzir']
  case('build malformed representation',['build'],b'bad',b'',66)
  case('build wrong expansion digest',['build'],flip(rep,16),b'',68)
  case('build valid representation invalid flow',['build'],encode(b'bad'),b'',2)
  pl,rl=struct.unpack_from('<II',raw,24);pp=len(raw)-pl-rl;rp=len(raw)-rl
  for label,bad,code in [('catalog ID',alter(raw,88,999),2),('catalog ABI',alter(raw,92,2),2),('component SHA',flip(raw,32+24),4),('invalid entry',alter(raw,16,999),5),('patch digest',flip(raw,pp+56),7),('receiver magic',flip(raw,rp),8),('trailing bytes',raw+b'x',2)]:
   case('raw refusal '+label,['flow'],bad,b'',code)
   case('represented refusal '+label,['build'],encode(bad),b'',code)
  case('direct patch before digest',['patch'],flip(fs['forward.pzp'],24),b'',4)
  case('direct patch after digest',['patch'],flip(fs['forward.pzp'],56),b'',5)
  case('direct decode digest mismatch',['decode'],flip(rep,16),b'',4)
  # Digest-valid updated file that fails structural inspection.
  c,r=comps(1);bad=bytearray(b);bad[0]=0
  packet=workflow(c,r,pr.wire(a,pr.delta(a,bytes(bad)),bytes(bad)),bgf(bytes(bad)))
  case('structurally invalid update',['build'],encode(packet),b'',6)
  packet=workflow(c,r,pr.wire(b,pr.delta(b,a),a),bgf(a))
  case('unrelated patch original',['build'],encode(packet),b'',7)
  packet=workflow(c,r,fs['forward.pzp'],bgf(a));case('receiver valid but different',['build'],encode(packet),b'',8)
  # Faulting entry accepted as data and not executed.
  bad=bytearray(b);entry=struct.unpack_from('<Q',bad,24)[0]-0x400000;bad[entry:entry+2]=b'\x0f\x0b'
  packet=workflow(c,r,pr.wire(a,pr.delta(a,bytes(bad)),bytes(bad)),bgf(bytes(bad)))
  case('faulting input never executed',['build'],encode(packet),bytes(bad))
  stale=jail/'.pzflow-received';stale.write_bytes(b'preserve')
  case('build stale receiver scratch',['build'],rep,b'',8);assert stale.read_bytes()==b'preserve';stale.unlink()
  stale.symlink_to('/core');case('build scratch symlink',['build'],rep,b'',8);assert stale.is_symlink();stale.unlink()
  assert {p.name for p in jail.iterdir()}=={'core'};ok('all isolated native tool commands clean','no libraries/procfs, no residue')
  # Actual v1 defect, corrected v2, and rollback from native build output.
  v1=case('actual rollback image',['build'],fs['reverse.pzir'],a)
  v2=case('actual repaired image',['build'],fs['forward.pzir'],b)
  app=jail/'app'
  def install(blob):
   app.write_bytes(blob);app.chmod(0o700)
  def appcase(label,raw,code,want,args=()):
   p=iso(args,raw,exe='/app');assert (p.returncode,p.stdout,p.stderr)==(code,want,b''),(label,p.returncode,code,p.stderr);ok(label,'isolated reviewed native application')
  install(v1);appcase('observed v1 empty contract defect',b'',2,b'');appcase('v1 nonempty correct',b'abc',0,digest(b'abc'))
  install(v2)
  cases=[b'',b'abc',b'\0\xff\r\n',bytes(range(256)),b'a'*65536,b'a'*65535,b'a'*65537,b'a'*131072]
  rng=random.Random(2507)
  cases.extend(rng.randbytes(rng.randrange(0,65537)) for _ in range(80))
  for i,data in enumerate(cases):
   code=0 if len(data)<=65536 else 2
   appcase(f'v2 stream {i} ({len(data)} bytes)',data,code,digest(data) if code==0 else b'')
  appcase('v2 arity',b'abc',1,b'',('extra',))
  # Read failure and write failure run directly on the reviewed fixture, no third-party runtime.
  fd=os.open(jail,os.O_RDONLY|os.O_DIRECTORY)
  try:p=sp.run([app],stdin=fd,capture_output=True,timeout=10);assert (p.returncode,p.stdout,p.stderr)==(3,b'',b'')
  finally:os.close(fd)
  ok('v2 directory read failure','native reviewed app')
  with open('/dev/full','wb') as f:p=sp.run([app],input=b'abc',stdout=f,stderr=sp.PIPE,timeout=10);assert p.returncode==3
  ok('v2 output failure','native reviewed app')
  # Real fragmented pipe across 64 KiB limit.
  data=rng.randbytes(65536);p=sp.Popen([app],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
  def feed():
   for i in range(0,len(data),71):p.stdin.write(data[i:i+71]);p.stdin.flush()
   p.stdin.close()
  q=threading.Thread(target=feed);q.start();out=p.stdout.read();err=p.stderr.read();q.join();assert (p.wait(timeout=10),out,err)==(0,digest(data),b'');ok('v2 fragmented pipe','native reviewed app')
  install(v1);appcase('rollback restores observed v1 empty defect',b'',2,b'');appcase('rollback nonempty correct',b'abc',0,digest(b'abc'));app.unlink()
  # Closed standard descriptor and final output failure fail without leaking output.
  p=sp.run([N,'link'],input=fs['streamdigest-v1.pzl'],capture_output=True,preexec_fn=lambda:os.close(2),timeout=10);assert (p.returncode,p.stdout)==(125,b'');ok('closed standard fd refused','native dispatcher')
  with open('/dev/full','wb') as f:p=sp.run([N,'build'],input=rep,stdout=f,stderr=sp.PIPE,cwd=jail,timeout=25);assert p.returncode==3
  assert {p.name for p in jail.iterdir()}=={'core'};ok('build output failure cleans receiver scratch','native')
  # Original fixture bytes unchanged after all runs.
  assert (R/'fixtures/streamdigest-v1.elf').read_bytes()==a and (R/'fixtures/streamdigest-v2.elf').read_bytes()==b;ok('originals preserved','native')
 with open(dest,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'integrated case groups passed')
if __name__=='__main__':main(sys.argv[1])
