"""Independent frozen reference differential, exact app oracle, isolated execution."""
import transport
import csv,hashlib,importlib.util,json,os,pathlib,random,resource,shutil,stat,struct,subprocess as sp,sys,tempfile
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
p=ROOT/'framework/bridge.py';assert hashlib.sha256(p.read_bytes()).hexdigest()=='9718091029828cb956a32c62ca61f71ec998c8735a3c5efc0a9b86d01cae1f99'
spec=importlib.util.spec_from_file_location('frozen_bridge',p);REF=importlib.util.module_from_spec(spec);spec.loader.exec_module(REF)
PREFIX=b'PZ-BGF/1 linux-x86_64-elf\n'
N=R/'pz-decode';LIMIT=1048576
def m(size,records):return dict(version='PZ-BGF/1',target='linux-x86_64-elf',size=size,records=records)
def wire(man):return PREFIX+str(man['size']).encode()+b'\n'+b''.join(x.encode()+b'\n' for x in man['records'])
def run(exe,args=(),data=b'',**kw):return sp.run([str(exe),*map(str,args)],input=data,capture_output=True,timeout=10,**kw)
def oracle(data,v):
 counts={b'INFO':0,b'WARN':0,b'ERROR':0,b'DEBUG':0,b'OTHER':0}
 lines=data.split(b'\n');
 if lines[-1]==b'':lines.pop()
 for line in lines:
  key=next((k for k in (b'INFO',b'WARN',b'ERROR',*([b'DEBUG'] if v==2 else [])) if line.startswith(k+b' ')),b'OTHER');counts[key]+=1
 return b''.join(k.lower()+b'='+str(counts[k]).encode()+b'\n' for k in (b'INFO',b'WARN',b'ERROR',*([b'DEBUG'] if v==2 else []),b'OTHER'))
def main(out,base):
 rows=[];rng=random.Random(24001);heads=[N,base/'decode-c-O0',base/'decode-c-O3'];app=(R/'app/logcount-v1').read_bytes()
 def ok(case,impl):rows.append((case,impl,'pass'))
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);dest=t/'out'
  def decoded(label,data,want):
   for e in heads:
    r=run(e,[dest],data)
    if want is None:assert r.returncode==2 and not dest.exists(),(label,e,r.returncode,r.stderr)
    else:
     assert (r.returncode,r.stdout,r.stderr)==(0,b'',b'') and dest.read_bytes()==want and stat.S_IMODE(dest.stat().st_mode)==0o600,(label,e,r.returncode,r.stderr);dest.unlink()
   ok(label,'native + C O0/O3')
  def case(label,man):
   try:want=REF.expand(man);REF.inspect_image(want)
   except ValueError:want=None
   decoded(label,wire(man),want)
  for v in (1,2):
   p=R/f'app/logcount-v{v}.json';man=json.loads(p.read_text());assert wire(man)==p.with_suffix('.pzb').read_bytes()==transport.frame(man)
   assert REF.expand(man)==p.with_suffix('').read_bytes();case('actual model-authored app v'+str(v),man)
  case('full literal',m(len(app),['h'+app.hex()]))
  case('overlap copy',m(len(app)+4096,['h'+app.hex(),'h61','c1,4095']))
  case('maximum bytes',m(LIMIT,['h'+app.hex(),'z'+str(LIMIT-len(app))]))
  case('maximum records',m(len(app)+8191,['h'+app.hex()]+['z1']*8191))
  case('record overflow',m(len(app)+8192,['h'+app.hex()]+['z1']*8192))
  for i in range(120):
   records=['h'+app.hex()];n=len(app)
   for _ in range(rng.randrange(1,18)):
    k=rng.randrange(1,128);op=rng.choice('hzc');records.append('h'+rng.randbytes(k).hex() if op=='h' else 'z'+str(k) if op=='z' else 'c'+str(rng.randrange(1,n+1))+','+str(k));n+=k
   case('random valid mixed records '+str(i),m(n,records))
   case('random size mismatch '+str(i),m(n+1,records))
  for i in range(176):
   b=bytearray(app);b[i]^=1<<(i%8);case('ELF/header changed byte '+str(i),m(len(b),['h'+b.hex()]))
  for field,fmt,values in [(32,'Q',(0,63,64,2**64-1)),(56,'H',(0,1,128,129,65535)),(176-112+8,'Q',(2**64-1,len(app)+1)),(64+16,'Q',(2**64-1,0)),(64+32,'Q',(0,2**64-1)),(64+40,'Q',(0,2**64-1)),(64+48,'Q',(0,1,3,4096,2**63)),(24,'Q',(0,2**64-1))]:
   for v in values:
    b=bytearray(app);struct.pack_into('<'+fmt,b,field,v);case('ELF field '+str(field)+' value '+str(v),m(len(b),['h'+b.hex()]))
  for rec in ('','h','hA0','h0','hxx','z0','z01','z-1','z+1','z1048577','z99999999','c0,1','c1,0','c99999,1','c1,01','c1,1048577','c01,1','c1,1,1','c1','x10','h00\r','h00\x00'):
   case('malformed '+repr(rec),m(len(app)+1,['h'+app.hex(),rec]))
  good=wire(m(len(app),['h'+app.hex()]))
  for label,b in [('missing newline',good[:-1]),('extra newline',good+b'\n'),('bad target',good.replace(b'linux-x86_64',b'linux-aarch64')),('CRLF',good.replace(b'\n',b'\r\n')),('leading zero',PREFIX+b'0'+good[len(PREFIX):]),('zero size',PREFIX+b'0\n'),('empty records',PREFIX+b'64\n'),('oversize wire',b'x'*(3*LIMIT+1)),('empty',b'')]:decoded(label,b,None)
  for e in heads:
   dest.write_bytes(b'keep');before=dest.stat().st_ino;r=run(e,[dest],good);assert r.returncode==3 and dest.read_bytes()==b'keep' and dest.stat().st_ino==before;dest.unlink();ok('exclusive existing output',e.name)
   sentinel=t/'sentinel';sentinel.write_bytes(b'keep');dest.symlink_to(sentinel);r=run(e,[dest],good);assert r.returncode==3 and sentinel.read_bytes()==b'keep' and dest.is_symlink();dest.unlink();ok('symlink output refusal',e.name)
   r=run(e,[dest],good,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_FSIZE,(64,64)));assert r.returncode==3 and not dest.exists(),(e,r.returncode);ok('real short write then EFBIG cleanup',e.name)
   r=run(e,[],good);assert r.returncode==1;ok('strict arguments',e.name)
   q=sp.Popen([e,dest],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
   for off in range(0,len(good),7):q.stdin.write(good[off:off+7]);q.stdin.flush()
   q.stdin.close();q.stdin=None;o,err=q.communicate(timeout=10);assert (q.returncode,o,err)==(0,b'',b'') and dest.read_bytes()==app;dest.unlink();ok('fragmented input pipe',e.name)
  for label,value in [('newline',m(64,['h00\nz64'])),('bad-type',m(64,[True])),('wrong-target',dict(m(64,['z64']),target='other')),('bool-size',m(True,['z64']))]:
   try:transport.frame(value)
   except ValueError:ok('host framing refuses '+label,'host adapter')
   else:raise AssertionError(label)
  badjson=t/'bad.json';badjson.write_text('{"version":"PZ-BGF/1","version":"PZ-BGF/1","target":"linux-x86_64-elf","size":64,"records":["z64"]}')
  r=sp.run([sys.executable,R/'transport.py',badjson],capture_output=True);assert r.returncode==2 and not r.stdout;ok('host duplicate key refusal','host adapter')
  # Application v1/v2 independently validated on the same stream corpus.
  datasets=[b'',b'\n',b'\n\n',b'INFO ',b'WARN x\nERROR x\nDEBUG x\nother\n',b'INFO\nINFOX\nINFO \ninfo \nERROR \x00\nDEBUG ',b'\x00\xff\nINFO \r\nWARN \n',b'x'*4095+b'\nERROR x',b'x'*4094+b'\nINFO x\n',b'INFO '+b'x'*2_000_000+b'\nWARN final']
  for i in range(160):
   data=b''
   for _ in range(rng.randrange(1,90)):
    data+=rng.choice([b'INFO ',b'WARN ',b'ERROR ',b'DEBUG ',b'info ',b'',b'\xff'])+rng.randbytes(rng.randrange(0,90))+b'\n'
   datasets.append(data if i%2 else data.rstrip(b'\n'))
  for v in (1,2):
   exes=[R/f'app/logcount-v{v}',base/f'logcount-v{v}-c-O0',base/f'logcount-v{v}-c-O3']
   for i,data in enumerate(datasets):
    want=oracle(data,v)
    for e in exes:
     r=run(e,data=data);assert (r.returncode,r.stdout,r.stderr)==(0,want,b''),(v,i,e,r,want)
    ok('logcount v'+str(v)+' corpus '+str(i),'native + C O0/O3')
   for e in exes:
    r=run(e,['extra']);assert r.returncode!=0 and not r.stdout;ok('app strict arity v'+str(v),e.name)
    fd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
    try:r=sp.run([e],stdin=fd,capture_output=True,timeout=5);assert r.returncode!=0 and not r.stdout
    finally:os.close(fd)
    ok('app read failure v'+str(v),e.name)
    with open('/dev/full','wb') as f:r=sp.run([e],input=b'INFO x',stdout=f,stderr=sp.PIPE,timeout=5);assert r.returncode!=0
    ok('app write failure v'+str(v),e.name)
  jail=t/'jail';jail.mkdir(mode=0o700);shutil.copy2(N,jail/'decode')
  for v in (1,2):
   b=(R/f'app/logcount-v{v}.pzb').read_bytes();argv=['/usr/bin/unshare','-Urn','/usr/sbin/chroot',str(jail)]
   r=sp.run([*argv,'/decode','/app'],input=b,capture_output=True,timeout=10);assert (r.returncode,r.stdout,r.stderr)==(0,b'',b'') and (jail/'app').read_bytes()==(R/f'app/logcount-v{v}').read_bytes() and stat.S_IMODE((jail/'app').stat().st_mode)==0o600
   (jail/'app').chmod(0o700);data=datasets[4];r=sp.run([*argv,'/app'],input=data,capture_output=True,timeout=10);assert (r.returncode,r.stdout,r.stderr)==(0,oracle(data,v),b'');(jail/'app').unlink();ok('isolated no-libraries no-procfs network namespace v'+str(v),'native receiver + app')
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
