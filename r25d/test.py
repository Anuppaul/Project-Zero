"""Independent differential acceptance, including genuine reviewed ELF revisions."""
import csv,os,random,struct,subprocess as sp,sys,tempfile
from pathlib import Path
from reference import patch,wire,MAX
from fixtures import R,revisions
from patch_layout import crypto
N=R/'pz-patch'
def build(t):
 (t/'sha256.bin').write_bytes(crypto())
 sp.run(['ld','-r','-b','binary','sha256.bin','-o','sha256.o'],cwd=t,check=True)
 sp.run(['objcopy','--rename-section','.data=.text,alloc,load,readonly,code,contents','sha256.o','sha256-text.o'],cwd=t,check=True)
 out=[N]
 for opt in ('O0','O3'):
  e=t/('C-'+opt)
  sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-s','-'+opt,R/'patch.c',t/'sha256-text.o','-Wl,-z,noexecstack','-o',e],check=True)
  out.append(e)
 return out
def run(e,b,args=()):return sp.run([e,*args],input=b,capture_output=True,timeout=20)
def alter(b,off,v):
 x=bytearray(b);struct.pack_into('<I',x,off,v);return bytes(x)
def flip(b,off):
 x=bytearray(b);x[off]^=1;return bytes(x)
def maxpacket():
 return wire(b'a'*MAX,[(i*4096,4096,b'b'*4096) for i in range(256)])
def main(dest):
 rows=[]
 def ok(name,impl='native + C-O0 + C-O3 + hashlib oracle'):rows.append((name,impl,'PASS'))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);heads=build(t)
  def case(label,b,expect=None):
   code,want=patch(b)
   if expect is not None:assert code==expect,(label,code,expect)
   for e in heads:
    p=run(e,b);assert (p.returncode,p.stdout,p.stderr)==(code,want,b''),(label,e,p.returncode,code,len(p.stdout),len(want))
   ok(label);return want
  jail=t/'jail';jail.mkdir();(jail/'patch').write_bytes(N.read_bytes());(jail/'patch').chmod(0o700)
  def isolated(p,b):return sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,p],input=b,capture_output=True,timeout=20)
  for name,a,b,stdin,ao,bo in revisions():
   for suffix,old,new in [('forward',a,b),('reverse',b,a)]:
    req=(R/'fixtures'/f'{name}-{suffix}.pzp').read_bytes()
    assert case(name+' '+suffix,req,0)==new
    p=isolated('/patch',req);assert (p.returncode,p.stdout,p.stderr)==(0,new,b'');ok(name+' isolated '+suffix,'native no-library no-procfs')
    assert case(name+' '+suffix+' wrong input digest',flip(req,24),4)==b''
    assert case(name+' '+suffix+' wrong output digest',flip(req,56),5)==b''
   assert (R/'fixtures'/f'{name}-v2.elf').read_bytes()==b
   for version,blob,expected in [('original',a,ao),('updated',b,bo),('rollback',case(name+' rollback again',(R/'fixtures'/f'{name}-reverse.pzp').read_bytes(),0),ao)]:
    p=jail/'app';p.write_bytes(blob);p.chmod(0o700)
    r=isolated('/app',stdin);assert (r.returncode,r.stdout,r.stderr)==(0,expected,b''),(name,version,r)
    assert p.read_bytes()==blob;ok(name+' '+version+' isolated behavior','native application')
    r=run(R.parent/'r25c/pz-inspect',blob);assert r.returncode==0;ok(name+' '+version+' structural inspection','native R25-C')
    p.unlink()
  assert set(x.name for x in jail.iterdir())=={'patch'};ok('patcher creates no files','native')
  rng=random.Random(2504)
  for i in range(200):
   a=rng.randbytes(rng.randrange(1,400));edits=[];end=0;prev=-1
   for _ in range(rng.randrange(1,12)):
    low=max(end,prev+1)
    if low>len(a):break
    off=rng.randrange(low,len(a)+1);old=rng.randrange(min(10,len(a)-off)+1);new=rng.randbytes(rng.randrange(1,15))
    edits.append((off,old,new));end=off+old;prev=off
   req=wire(a,edits);b=case(f'random {i}',req,0)
   assert case(f'random inverse {i}',wire(b,[(0,len(b),a)]),0)==a
   case(f'random before digest {i}',flip(req,24+i%32),4);case(f'random after digest {i}',flip(req,56+i%32),5)
  for label,a,edits in [('insert beginning',b'abc',[(0,0,b'!')]),('insert EOF',b'abc',[(3,0,b'!')]),('delete beginning',b'abc',[(0,1,b'')]),('delete end',b'abc',[(2,1,b'')]),('full replacement',b'a',[(0,1,b'bcd')]),('adjacent',b'abcdef',[(0,2,b'x'),(2,2,b'y'),(4,2,b'z')]),('unchanged',b'a',[(0,1,b'a')])]:case(label,wire(a,edits),0)
  b=wire(b'abcdefgh',[(0,2,b'12'),(4,2,b'34')])
  for i in range(len(b)):case('truncation '+str(i),b[:i])
  for i in range(120):case('header/descriptor mutation '+str(i),flip(b,i))
  for off,vals in [(8,[0,MAX+1,0xffffffff]),(12,[0,MAX+1,0xffffffff]),(16,[0,257,0xffffffff]),(20,[1]),(88,[9,0xffffffff]),(92,[9,0xffffffff]),(96,[9,0xffffffff]),(100,[1]),(104,[0,1,9]),(108,[9]),(112,[0xffffffff]),(116,[1])]:
   for v in vals:case(f'field {off}={v}',alter(b,off,v),2)
  case('zero edit',wire(b'abc',[(1,0,b'')],b'abc'),2)
  case('output empty',wire(b'a',[(0,1,b'')],b''),2)
  case('trailing',b+b'!',2);case('oversized wire',b'X'*0x202001,2)
  m=maxpacket();assert len(m)==2101336;case('maximum 1MiB 256 edits exact maximum wire',m,0)
  case('maximum output insertion',wire(b'a',[(0,0,b'b'*(MAX-1))]),0)
  case('maximum input deletion',wire(b'a'*MAX,[(1,MAX-1,b'')]),0)
  for e in heads:
   p=run(e,b,('extra',));assert (p.returncode,p.stdout,p.stderr)==(1,b'',b'');ok('arity',e.name)
   fd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
   try:p=sp.run([e],stdin=fd,capture_output=True,timeout=10);assert (p.returncode,p.stdout)==(3,b'')
   finally:os.close(fd)
   ok('read error',e.name)
   with open('/dev/full','wb') as f:p=sp.run([e],input=b,stdout=f,stderr=sp.PIPE,timeout=10);assert p.returncode==3
   ok('write error',e.name)
   p=sp.Popen([e],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
   for i in range(0,len(b),3):p.stdin.write(b[i:i+3]);p.stdin.flush()
   p.stdin.close();assert p.stdout.read()==patch(b)[1] and p.stderr.read()==b'' and p.wait(timeout=10)==0;ok('fragmented pipe',e.name)
 with open(dest,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(sys.argv[1])
