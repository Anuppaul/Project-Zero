"""Native SDK handoff differential, actual isolated callers and Core compatibility."""
import csv,hashlib,os,random,struct,subprocess as sp,sys,tempfile,threading
from pathlib import Path
from catalog import R,entries,pack,digest,archived
from reference import build,MAX,CAP
from fixtures import evidence,wire,caller,linked
N=R/'pz-sdk'
def flip(b,i):
 x=bytearray(b);x[i]^=1;return bytes(x)
def alter(b,i,v):
 x=bytearray(b);struct.pack_into('<I',x,i,v);return bytes(x)
def pin(raw):
 n=struct.unpack_from('<I',raw,12)[0] if len(raw)>=16 else 0
 return digest(raw[40:40+n]).hex()
def run(raw,p=None,args=None):
 return sp.run([N,*([p if p is not None else pin(raw)] if args is None else args)],input=raw,capture_output=True,timeout=30)
def main(dest):
 rows=[]
 def ok(label,impl='native + independent SHA/layout oracle'):rows.append((label,impl,'PASS'))
 def case(label,raw,p=None,expect=None):
  p=pin(raw) if p is None else p;code,want=build(p,raw)
  if expect is not None:assert code==expect,(label,code,expect)
  o=run(raw,p);assert (o.returncode,o.stdout,o.stderr)==(code,want,b''),(label,o.returncode,code,len(o.stdout),len(want),o.stderr)
  ok(label);return want
 fs=evidence()
 for k,v in fs.items():assert (R/'fixtures'/k).read_bytes()==v,k;ok('frozen '+k,'independent fixture oracle')
 for label in ('v10','v11','extended'):
  assert case(label+' build',fs[label+'.pzs'],expect=0)==fs[label+'.elf']
 raw=fs['v10.pzs'];catlen=struct.unpack_from('<I',raw,12)[0];n,r=struct.unpack_from('<II',raw,16)
 desc=40+catlen;rel=desc+56*n;lit=rel+24*r
 # unchanged selector accepts distinct out-of-band digest, rejects catalog substitution with old pin.
 case('new catalog under old trust pin',fs['extended.pzs'],pin(raw),4)
 case('incorrect trusted digest',raw,'0'*64,4)
 for arg in ['', 'a'*63, 'a'*65, 'A'*64, 'g'*64, '0'*63+'G']:
  case('invalid pin syntax '+repr(arg),raw,arg,1)
 for args in [[],['x','y']]:
  o=run(raw,args=args);assert (o.returncode,o.stdout,o.stderr)==(1,b'',b'');ok('arity '+str(args),'native')
 for i in range(40):case('truncated request header '+str(i),raw[:i],expect=2)
 for off,values in [(8,[0,2,0xffffffff]),(12,[0,23,0xffffffff]),(16,[0,33,0xffffffff]),(20,[257,0xffffffff]),(32,[MAX+1,0xffffffff]),(36,[1])]:
  for value in values:case(f'request field {off}={value}',alter(raw,off,value),expect=2)
 for i in range(8):case('request magic flip '+str(i),flip(raw,i),expect=2)
 # Re-pin modified catalog deliberately to verify structural validation, not merely outer hash.
 for i in range(24):case('catalog header byte flip '+str(i),flip(raw,40+i),expect=5)
 for off,values in [(24,[0,2,0xffffffff]),(28,[0]),(32,[0,MAX+1,0xffffffff]),(36,[0,3,8192]),(40,[2,0xffffffff]),(44,[1])]:
  for value in values:case(f'catalog field {off}={value}',alter(raw,40+off,value),expect=5)
 for i in range(5):
  for k in [24,31,55]:case(f'catalog entry {i} digest byte {k}',flip(raw,40+24+56*i+k),expect=5)
 # Duplicate/reordered IDs, unused entry data corruption, trusted pin set to modified bytes.
 case('duplicate catalog IDs',alter(raw,40+24+56,1),expect=5)
 case('catalog unused final data corrupted',flip(raw,40+catlen-1),expect=5)
 case('catalog outer pin refusal first',flip(raw,40+catlen-1),pin(raw),4)
 for off,values in [(0,[999,0xffffffff]),(4,[0,2,0xffffffff]),(8,[0,1,0xffffffff]),(12,[0,1,0xffffffff]),(16,[1,2,4096]),(20,[1,2])]:
  for value in values:case(f'selected request field {off}={value}',alter(raw,desc+56+off,value),expect=6)
 for i in range(32):case('selected digest mismatch '+str(i),flip(raw,desc+56+24+i),expect=6)
 case('literal ABI mismatch',alter(raw,desc+4,1),expect=6)
 for i in range(32):case('literal digest mismatch '+str(i),flip(raw,desc+24+i),expect=7)
 case('literal byte corruption',flip(raw,lit),expect=7)
 case('literal size too large',alter(raw,desc+8,MAX+1),expect=2)
 case('literal trailing byte',raw+b'x',expect=2)
 case('literal truncated',raw[:-1],expect=2)
 case('bad entry component',alter(raw,24,999),expect=8)
 case('bad entry offset',alter(raw,28,0xffffffff),expect=8)
 for off,value in [(0,999),(4,0xffffffff),(8,999),(12,0xffffffff),(16,3),(20,1)]:
  case('relocation field '+str(off),alter(raw,rel+off,value),expect=8)
 case('overlapping relocation',raw[:rel+24]+raw[rel:rel+24]+raw[rel+48:],expect=8)
 # Catalog max size and entries; 32 selected components, 256 relocations, 1MiB ELF.
 es=[(i,1,b'x',1,1) for i in range(1,63)]+[(63,1,b'x'*(4096-24-56*64-62),1,1),(64,1,b'A'*(MAX-4096),1,1)]
 cat=pack(es);assert len(cat)==MAX
 code=b'\x0f\x0b'+bytes(2048)
 cs=[(0,0,code,len(code),1,0)]+[(0,0,b'\x90',1,1,0)]*30+[(64,1,es[-1][2],len(es[-1][2]),1,1)]
 rs=[(0,2+i*8,31,i,2,0) for i in range(256)]
 packet=wire(cat,cs,rs);assert len(case('64 catalog entries 1MiB catalog wire 32 components 256 relocs 1MiB ELF, faulting entry not executed',packet,expect=0))==MAX
 oversize_cat=pack([(1,1,b'x'*MAX,1,1)])
 case('catalog wire exceeds pinned SHA input bound',wire(oversize_cat,[(0,0,b'\x0f\x0b',2,1,0)],[]),expect=2)
 case('expanded payload over bound',wire(cat,[(0,0,b'x'*MAX,MAX,1,0),(64,1,es[-1][2],len(es[-1][2]),1,1)],[]),expect=2)
 case('exact maximum literal input, linker extent refusal',wire(cat,[(0,0,b'x'*MAX,MAX,1,0)],[]),expect=8)
 case('wire capacity refusal',b'x'*CAP,expect=2)
 # Arbitrary new catalog IDs, ABI versions, byte patterns; selected non-code data never executed.
 rng=random.Random(2601)
 for i in range(40):
  ids=sorted(rng.sample(range(1,100000),rng.randrange(1,12)));es=[(id,rng.randrange(1,5),rng.randbytes(rng.randrange(1,256)),1<<rng.randrange(5),1) for id in ids]
  id,v,b,align,k=rng.choice(es);cs=[(0,0,b'\x0f\x0b',2,1,0),(id,v,b,len(b),align,k)]
  case('random external catalog '+str(i),wire(pack(es),cs,[]),expect=0)
 # A very high unsigned ID valid (no signed ordering mistake).
 es=[(0xffffffff,0xffffffff,b'a',1,1)]
 case('max unsigned ID/ABI',wire(pack(es),[(0,0,b'\x0f\x0b',2,1,0),(0xffffffff,0xffffffff,b'a',1,1,1)],[]),expect=0)
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);jail=t/'jail';jail.mkdir()
  for name,src in [('sdk',N),('core',R.parent/'r25g/pz-core')]:
   f=jail/name;f.write_bytes(src.read_bytes());f.chmod(0o700)
  def iso(exe,args,data):
   return sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/'+exe,*args],input=data,capture_output=True,timeout=30,cwd=jail)
  image=archived();offsets=[160,4384,4518,5360,5530]
  for label in ('v10','v11','extended'):
   req=fs[label+'.pzs'];p=iso('sdk',[pin(req)],req);assert (p.returncode,p.stdout,p.stderr)==(0,fs[label+'.elf'],b'');ok(label+' isolated SDK build','native no-library/no-procfs')
   app=jail/'app';app.write_bytes(p.stdout);app.chmod(0o700)
   inspected=iso('core',['inspect'],p.stdout);assert inspected.returncode==0;ok(label+' Core inspect','frozen native Core')
   encoded=iso('core',['encode'],p.stdout);assert encoded.returncode==0;decoded=iso('core',['decode'],encoded.stdout);assert (decoded.returncode,decoded.stdout,decoded.stderr)==(0,p.stdout,b'');ok(label+' Core representation','frozen native Core')
   if label!='extended':
    im=image['lib/network-sdk-v1.'+('0' if label=='v10' else '1')+'.bin']
    for i,off in enumerate(offsets,1):
     a=iso('app',[],struct.pack('<II',i,1));assert (a.returncode,a.stdout,a.stderr)==(0,digest(im[off:off+16]),b''),(label,i,a);ok(label+' resolver/SHA/writer export '+str(i),'isolated actual caller')
    for i,v in [(0,1),(6,1),(0xffffffff,1),(1,0),(1,2),(1,0xffffffff)]:
     a=iso('app',[],struct.pack('<II',i,v));assert (a.returncode,a.stdout,a.stderr)==(2,b'',b'');ok(label+f' invalid export {i}/{v}','isolated actual caller')
    for data in (b'',b'x'*7,b'x'*9,b'x'*100):
     a=iso('app',[],data);assert (a.returncode,a.stdout,a.stderr)==(2,b'',b'');ok(label+' invalid input '+str(len(data)),'isolated actual caller')
   else:
    for i in range(30):
     x,y=(0xffffffffffffffff,2) if i==0 else (rng.getrandbits(64),rng.getrandbits(64));a=iso('app',[],struct.pack('<QQ',x,y));assert (a.returncode,a.stdout,a.stderr)==(0,struct.pack('<Q',(x+y)&0xffffffffffffffff),b'');ok('external new add64 '+str(i),'isolated actual caller')
    for data in (b'',b'x'*15,b'x'*17):
     a=iso('app',[],data);assert (a.returncode,a.stdout,a.stderr)==(2,b'',b'');ok('add64 invalid '+str(len(data)),'isolated actual caller')
   app.unlink()
  # Existing Core PZFLOW1 path stays byte-identical.
  p=iso('core',['build'],(R.parent/'r25g/fixtures/forward.pzir').read_bytes());assert (p.returncode,p.stdout,p.stderr)==(0,(R.parent/'r25g/fixtures/streamdigest-v2.elf').read_bytes(),b'');ok('frozen Core PZFLOW1 compatibility','native')
  assert {p.name for p in jail.iterdir()}=={'sdk','core'};ok('no SDK filesystem residue','native isolated')
  fd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
  try:p=sp.run([N,pin(raw)],stdin=fd,capture_output=True,timeout=10);assert (p.returncode,p.stdout)==(3,b'')
  finally:os.close(fd)
  ok('read failure','native')
  with open('/dev/full','wb') as f:p=sp.run([N,pin(raw)],input=raw,stdout=f,stderr=sp.PIPE,timeout=30);assert p.returncode==3
  ok('write failure','native')
  p=sp.run([N,pin(raw)],input=raw,capture_output=True,preexec_fn=lambda:os.close(2),timeout=10);assert (p.returncode,p.stdout)==(3,b'');ok('closed standard fd','native')
  p=sp.Popen([N,pin(raw)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
  def feed():
   for i in range(0,len(raw),73):p.stdin.write(raw[i:i+73]);p.stdin.flush()
   p.stdin.close()
  q=threading.Thread(target=feed);q.start();o=p.stdout.read();err=p.stderr.read();q.join();assert (p.wait(timeout=30),o,err)==(0,fs['v10.elf'],b'');ok('fragmented SDK input','native')
 with open(dest,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(sys.argv[1])
