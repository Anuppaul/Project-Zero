"""Differential native/C/oracle; no input executable run."""
import csv,json,os,random,struct,subprocess as sp,sys,tempfile,signal
from pathlib import Path
from reference import inspect,wrap,MAX
from fixtures import R,evidence,retained
N=R/'pz-inspect'
def build(t):
 heads=[N]
 for opt in ('O0','O3'):
  e=t/('C-'+opt);sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-s','-'+opt,R/'inspect.c','-o',e],check=True);heads.append(e)
 return heads
def run(e,b,args=()):return sp.run([e,*args],input=b,capture_output=True,timeout=10)
def alter(b,off,v,fmt='I'):
 x=bytearray(b);struct.pack_into('<'+fmt,x,off,v);return bytes(x)
def layout(cs,rs=(),entry=(0,0),v=2):
 return b'PZLAY0'+str(v).encode()+b'\0'+struct.pack('<6I',len(cs),len(rs),*entry,sum(len(b) for b,m,a,k in cs),0)+b''.join(struct.pack('<4I',len(b),m,a,k) if v==2 else struct.pack('<II',len(b),a) for b,m,a,k in cs)+b''.join(struct.pack('<6I',*r) for r in rs)+b''.join(b for b,m,a,k in cs)
def linked(req,v=2):
 p=R.parent/('r25b/pz-link2' if v==2 else 'r25a/pz-link');r=run(p,req);assert r.returncode==0,(v,r.returncode);return r.stdout
def main(dest):
 rows=[]
 def ok(case,impl):rows.append((case,impl,'PASS'))
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);heads=build(t)
  def case(label,b,expect=None):
   code,want=inspect(b)
   if expect is not None:assert code==expect,(label,code,expect)
   for e in heads:
    r=run(e,b);assert (r.returncode,r.stdout,r.stderr)==(code,want,b''),(label,e,r.returncode,code,r.stdout.hex(),want.hex())
   ok(label,'native + C-O0 + C-O3 + independent reference')
   return code,want
  for name,b,rs in retained():
   case('raw '+name,b,0)
   if rs:
    packet=wrap(b,rs);assert (R/'fixtures'/f'{name}.pzi').read_bytes()==packet;case('explicit evidence '+name,packet,0)
    for i,(src,dst,k,res) in enumerate(rs):
     x=bytearray(b);x[src]^=1;case(f'{name} corrupt encoded relocation {i}',wrap(bytes(x),rs),7)
     bad=list(rs);bad[i]=(src,dst,k,1);case(f'{name} bad reserved evidence {i}',wrap(b,bad),7)
  # A structurally valid executable may contain faulting or hostile instructions; none run.
  jail=t/'jail';jail.mkdir();p=jail/'inspect';p.write_bytes(N.read_bytes());p.chmod(0o700)
  for name,b,rs in retained():
   for packet in [b]+([wrap(b,rs)] if rs else []):
    r=sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/inspect'],input=packet,capture_output=True,timeout=10)
    assert (r.returncode,r.stdout,r.stderr)==(*inspect(packet),b''),(name,r);ok('isolated inspector '+name,'no-library no-procfs')
  assert set(x.name for x in jail.iterdir())=={'inspect'};ok('inspector creates no file in chroot','native')
  rng=random.Random(2503)
  for i in range(200):
   v=1 if i%3==0 else 2;n=rng.randrange(1,12);classes=[0]*n if v==1 else sorted([0]+[rng.randrange(3) for _ in range(n-1)])
   cs=[];rs=[]
   for j,k in enumerate(classes):
    fs=rng.randrange(16,300);ms=fs
    if v==2 and j==n-1 and k==2 and i%2==0:
     ms+=rng.randrange(1,8192)
     if i%4==0:fs=0
    b=bytearray(rng.randbytes(fs));a=1<<rng.randrange(13)
    for o in range(0,fs-7,16):
     if rng.randrange(4)==0:
      kind=rng.choice((1,2));b[o:o+(4 if kind==1 else 8)]=bytes(4 if kind==1 else 8);rs.append((j,o,rng.randrange(n),0,kind,0))
    cs.append((bytes(b),ms,a,k))
   req=layout(cs,rs[:256],(0,0),v);b=linked(req,v);rs=evidence(req)
   case('random raw '+str(i),b,0)
   if rs:
    case('random evidence '+str(i),wrap(b,rs),0)
    src,dst,k,_=rs[0];x=bytearray(b);x[src]^=1;case('random corrupt evidence '+str(i),wrap(x,rs),7)
  name,b,rs=next(x for x in retained() if x[0]=='r25b-all-segments')
  # Header, every program-header byte, padding, arbitrary data/relocation bytes.
  for i in range(288):
   x=bytearray(b);x[i]^=1<<(i%8);case('header/phdr mutation '+str(i),bytes(x))
  for i in range(288):case('truncated '+str(i),b[:i])
  for off,vals in [(24,[0,0x400000,0x40011f,0x401000,0xffffffffffffffff]),(32,[0,63,0xffffffffffffffff]),(64+8,[1,0x1000,0xffffffffffffffff]),(64+16,[0,0x400001,0xffffffffffffffff]),(64+32,[0,288,MAX+1,0xffffffffffffffff]),(64+40,[0,MAX+1,0xffffffffffffffff]),(120+8,[0,0x1001,0xffffffffffffffff]),(176+40,[0,MAX+1,0xffffffffffffffff])]:
   for val in vals:case(f'bad wide field {off}={val}',alter(b,off,val,'Q'))
  for off,vals in [(68,[0,6,7]),(124,[5,6,7]),(180,[4,5,7]),(236,[0,7]),(56,[0,1,3,5,65535])]:
   for val in vals:case(f'bad flags/count {off}={val}',alter(b,off,val,'H' if off==56 else 'I'),4 if off in (56,236) else 5)
  for off in (376,4095,4100,8191):
   x=bytearray(b);x[off]=1;case('intersegment padding '+str(off),bytes(x),5)
  case('trailing byte',b+b'x',5)
  case('last segment truncated',b[:-1],5)
  case('zero input',b'',2);case('oversize raw',b'x'*(MAX+1),2);case('oversize wire',b'x'*0x102001,2)
  packet=wrap(b,rs)
  formatted=sp.run([sys.executable,R/'report.py'],input=inspect(packet)[1],capture_output=True,timeout=10)
  info=json.loads(formatted.stdout);assert formatted.returncode==0 and info['profile']==2 and info['evidence_count']==len(rs) and info['segments'][-1]['memsz']>info['segments'][-1]['filesz'];ok('native success report display','external formatter')
  formatted=sp.run([sys.executable,R/'report.py'],input=inspect(packet[:-1])[1],capture_output=True,timeout=10)
  assert formatted.returncode==2 and json.loads(formatted.stdout)['category']=='input';ok('native refusal report display','external formatter')
  for label,raw in [('bad wrapper magic',packet[:4]+b'xxxx'+packet[8:]),('wrapper truncated',packet[:-1]),('wrapper trailing',packet+b'x'),('wrapper count zero',alter(packet,12,0)),('wrapper count 257',alter(packet,12,257)),('wrapper size overflow',alter(packet,8,0xffffffff))]:case(label,raw,2)
  src,dst,k,_=rs[0]
  for label,rr in [('source header',[(24,dst,k,0)]),('source gap',[(376,dst,k,0)]),('source BSS',[(12288,dst,k,0)]),('source overflow',[(0xffffffff,dst,k,0)]),('source crosses segment',[(374,dst,1,0)]),('target header',[(src,24,k,0)]),('target gap',[(src,4095,k,0)]),('target beyond',[(src,16384,k,0)]),('target overflow',[(src,0xffffffff,k,0)]),('wrong kind',[(src,dst,3,0)]),('unsorted',list(reversed(rs))),('overlap',[rs[0],rs[0]])]:
   case(label,wrap(b,rr),7)
  # Exact boundaries and max evidence; actual native linker used.
  req=layout([(bytes(2048),2048,1,0),(b'',MAX-4096,1,2)],[(0,i*8,1,MAX-4096-1,2,0) for i in range(256)])
  img=linked(req);case('256 evidence max mapped extent',wrap(img,evidence(req)),0)
  req=layout([(bytes(MAX-288),MAX-288,1,0)]);img=linked(req);case('max raw exactly 1 MiB',img,0)
  req=layout([(bytes(MAX-288),MAX-288,1,0)],[(0,i*8,0,0,2,0) for i in range(256)]);img=linked(req);case('max ELF and evidence combined',wrap(img,evidence(req)),0)
  for e in heads:
   r=run(e,b,('extra',));assert (r.returncode,r.stdout)==(1,b'');ok('arity',e.name)
   fd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
   try:r=sp.run([e],stdin=fd,capture_output=True,timeout=10);assert (r.returncode,r.stdout)==(3,b'')
   finally:os.close(fd)
   ok('read error',e.name)
   with open('/dev/full','wb') as f:r=sp.run([e],input=b,stdout=f,stderr=sp.PIPE,timeout=10);assert r.returncode==3
   ok('write error',e.name)
   p=sp.Popen([e],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
   for i in range(0,len(packet),13):p.stdin.write(packet[i:i+13]);p.stdin.flush()
   p.stdin.close();p.stdin=None;o,err=p.communicate(timeout=10);assert (p.returncode,o,err)==(*inspect(packet),b'');ok('fragmented pipe',e.name)
 with dest.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(Path(sys.argv[1]))
