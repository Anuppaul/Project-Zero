"""Independent oracle, strict negative testing, native workflow roundtrip and isolation."""
import csv,hashlib,os,random,struct,subprocess as sp,sys,tempfile,threading
from pathlib import Path
from dictionary import R,FORMS
from reference import encode,decode,header,MAX,WIRE
N=R/'pz-repr'
def run(mode,b):return sp.run([N,mode],input=b,capture_output=True,timeout=25)
def flip(b,i):
 x=bytearray(b);x[i]^=1;return bytes(x)
def alter(b,i,v):
 x=bytearray(b);struct.pack_into('<I',x,i,v);return bytes(x)
def main(dest,sizes):
 rows=[];measure=[]
 def ok(name,impl='native + independent hashlib/byte oracle'):rows.append((name,impl,'PASS'))
 def roundtrip(name,b,record=False):
  oracle=encode(b);r=run('e',b);assert (r.returncode,r.stdout,r.stderr)==(0,oracle,b''),(name,'encode',r.returncode,len(r.stdout),len(oracle))
  assert decode(r.stdout)==(0,b)
  d=run('d',r.stdout);assert (d.returncode,d.stdout,d.stderr)==(0,b,b''),(name,'decode',d.returncode,len(d.stdout),len(b))
  ok(name)
  if record:measure.append((name,len(b),len(oracle)))
  return oracle
 def case(name,b,expected=None):
  code,want=decode(b)
  if expected is not None:assert code==expected,(name,code,expected)
  p=run('d',b);assert (p.returncode,p.stdout,p.stderr)==(code,want,b''),(name,p.returncode,code,len(p.stdout),len(want));ok(name);return want
 # Exact every dictionary entry with distinctive middle bytes and near misses.
 for i,(p,m,s) in enumerate(FORMS,16):
  raw=p+bytes([0xfe])*m+s;w=roundtrip(f'form {i:02x}',raw)
  assert w[48]==i,(i,w.hex());case(f'direct form {i:02x}',header(raw)+bytes([i])+bytes([0xfe])*m,0)
  if m:case(f'truncated middle {i:02x}',header(raw)+bytes([i])+bytes([0xfe])*(m-1),2)
  if s:roundtrip(f'suffix near miss {i:02x}',raw[:-1]+b'\xff')
  for k in range(len(raw)):roundtrip(f'form prefix {i:02x}/{k}',raw[:k])
 rng=random.Random(2506)
 roundtrip('empty',b'',True);roundtrip('all byte values',bytes(range(256)),True)
 for n in [1,2,3,4,5,65534,65535,65536,65537,131070,131071,MAX]:
  roundtrip('zeros '+str(n),bytes(n),n in (65535,MAX))
 for n in [1,2,3,65534,65535,65536,65537,MAX]:
  roundtrip('literal length '+str(n),b'\xcc'*n,n==MAX)
 for i in range(220):
  n=rng.randrange(0,4097);b=rng.randbytes(n)
  if i%3==0:
   p,m,s=rng.choice(FORMS);b=b[:n//2]+p+rng.randbytes(m)+s+b[n//2:]
  roundtrip('random '+str(i),b)
 roundtrip('random max 1 MiB',rng.randbytes(MAX),True)
 # One literal byte per record at exact maximum legal wire accepted; noncanonical allowed.
 raw=b'\x7f'*MAX;w=header(raw)+b'\0\1\0\x7f'*MAX;assert len(w)==WIRE
 case('max noncanonical wire',w,0)
 case('wire max plus one',w+b'\0',2)
 p=run('e',b'x'*(MAX+1));assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'');ok('oversized encode')
 # Native real binaries, SDK raw component, workflow and patch request (all frozen).
 files=['r24a/pz-decode','r25a/pz-link','r25b/pz-link2','r25c/pz-inspect','r25d/pz-patch','r25e/pz-flow','r25e/fixtures/original.elf','r25e/fixtures/updated.elf','r25e/fixtures/workflow.pzf','r25d/fixtures/byteaudit-forward.pzp','r25b/fixtures/all-segments.elf','r24b/app/byteaudit-v1','r24b/app/byteaudit-v2']
 for f in files:roundtrip(f,(R.parent/f).read_bytes(),True)
 from repr_layout import crypto
 roundtrip('SDK exact SHA-256 component',crypto(),True)
 # Generated encoder fixtures are frozen evidence, not source of dictionary.
 w=(R/'fixtures/workflow.pzir').read_bytes();req=(R.parent/'r25e/fixtures/workflow.pzf').read_bytes();assert w==encode(req);assert case('frozen workflow representation',w,0)==req
 # Real pipeline consumes decoded PZFLOW1; native flow output independently verified.
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);p=sp.Popen([N,'d'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
  f=sp.Popen([R.parent/'r25e/pz-flow'],stdin=p.stdout,stdout=sp.PIPE,stderr=sp.PIPE,cwd=t);p.stdout.close();p.stdin.write(w);p.stdin.close()
  out,err=f.communicate(timeout=25);assert p.wait(timeout=25)==0 and p.stderr.read()==b'' and (f.returncode,out,err)==(0,(R.parent/'r25e/fixtures/updated.elf').read_bytes(),b'');assert not list(t.iterdir());ok('native representation -> native authoring flow','actual native pipe')
  jail=t/'jail';jail.mkdir()
  for name,src in [('repr',N),('flow',R.parent/'r25e/pz-flow')]:
   f=jail/name;f.write_bytes(src.read_bytes());f.chmod(0o700)
  def iso(name,mode,raw):
   return sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/'+name,*mode],input=raw,capture_output=True,timeout=25,cwd=jail)
  e=iso('repr',['e'],req);assert (e.returncode,e.stdout,e.stderr)==(0,w,b'');ok('isolated native encode','no libraries/procfs')
  d=iso('repr',['d'],e.stdout);assert (d.returncode,d.stdout,d.stderr)==(0,req,b'');ok('isolated native decode','no libraries/procfs')
  f=iso('flow',[],d.stdout);assert (f.returncode,f.stdout,f.stderr)==(0,(R.parent/'r25e/fixtures/updated.elf').read_bytes(),b'');ok('isolated native decoded workflow','no libraries/procfs')
  app=jail/'app';app.write_bytes(f.stdout);app.chmod(0o700);a=iso('app',[],b'');assert (a.returncode,a.stdout,a.stderr)==(0,hashlib.sha256(b'component catalog version 2').digest(),b'');ok('actual decoded workflow app','reviewed isolated execution');app.unlink()
  assert {x.name for x in jail.iterdir()}=={'repr','flow'};ok('no runtime scratch residue','native')
  # A structurally executable byte stream is never executed by representation.
  trap=b'\x0f\x0b'+b'\xff'*10;roundtrip('faulting bytes treated as data',trap)
 # Header & record corruption, exhaustive all unsupported IDs.
 raw=b'A'+bytes(20)+b'\xb8\x2a\0\0\0'+b'\x0f\x05'+b'Z';w=roundtrip('mixed literal zero forms',raw)
 for i in range(len(w)):case('truncated '+str(i),w[:i])
 for i in range(len(w)):case('bit mutation '+str(i),flip(w,i))
 for i in range(32):case('digest mutation '+str(i),flip(w,16+i),4)
 for off,vals in [(8,[0,1,MAX+1,0xffffffff]),(12,[1,0xffffffff])]:
  for v in vals:case(f'header field {off}={v}',alter(w,off,v),2)
 for i in range(2,256):
  if not 16<=i<16+len(FORMS):case(f'unknown record {i:02x}',header(b'x')+bytes([i]),2)
 for name,w2,code in [('zero literal',header(b'')+b'\0\0\0',2),('zero run zero',header(b'')+b'\1\0\0',2),('literal truncated',header(b'ab')+b'\0\2\0a',2),('literal overflow',header(b'a')+b'\0\2\0ab',2),('zero overflow',header(b'a')+b'\1\2\0',2),('short expansion',header(b'ab')+b'\0\1\0a',2),('extra record',header(b'a')+b'\0\1\0a\1\1\0',2),('wrong digest with valid structure',header(b'a')+b'\0\1\0b',4),('noncanonical single zero',header(b'\0')+b'\1\1\0',0)]:case(name,w2,code)
 for args in [[],['x'],['encode'],['d','extra']]:
  r=sp.run([N,*args],input=b'',capture_output=True,timeout=10);assert (r.returncode,r.stdout,r.stderr)==(1,b'',b'');ok('usage '+str(args),'native')
 for mode,data in [('e',raw),('d',encode(raw))]:
  fd=os.open(R,os.O_RDONLY|os.O_DIRECTORY)
  try:r=sp.run([N,mode],stdin=fd,capture_output=True,timeout=10);assert (r.returncode,r.stdout,r.stderr)==(3,b'',b'')
  finally:os.close(fd)
  ok(mode+' read error','native')
  with open('/dev/full','wb') as f:r=sp.run([N,mode],input=data,stdout=f,stderr=sp.PIPE,timeout=10);assert r.returncode==3
  ok(mode+' write error','native')
  q=sp.Popen([N,mode],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
  def feed():
   for i in range(0,len(data),3):q.stdin.write(data[i:i+3]);q.stdin.flush()
   q.stdin.close()
  thread=threading.Thread(target=feed);thread.start();out=q.stdout.read();err=q.stderr.read();thread.join();assert (q.wait(timeout=10),out,err)==(0,encode(raw) if mode=='e' else raw,b'');ok(mode+' fragmented input','native')
 with open(dest,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 with open(sizes,'w',newline='') as f:w=csv.writer(f);w.writerow(('workload','raw_bytes','represented_bytes'));w.writerows(measure)
 print(len(rows),'case groups passed;',len(measure),'representation size observations')
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
