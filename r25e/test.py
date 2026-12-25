"""Differential native/C/oracle and actual isolated native lifecycle."""
import csv,os,random,struct,subprocess as sp,sys,tempfile
from pathlib import Path
from catalog import R,CAT,digest
from flow_layout import tools
from reference import flow,patch
from fixtures import evidence,layout,native_link,bgf,boundary,flow as wire
N=R/'pz-flow'
def build(t):
 objects=[]
 for name,b in dict(tools(),sha256=CAT[1],writer=CAT[2]).items():
  (t/(name+'.bin')).write_bytes(b)
  sp.run(['ld','-r','-b','binary',name+'.bin','-o',name+'.o'],cwd=t,check=True)
  dest=name+'-obj.o';section='.text,alloc,load,readonly,code,contents' if name=='sha256' else '.rodata,alloc,load,readonly,data,contents'
  sp.run(['objcopy','--rename-section','.data='+section,name+'.o',dest],cwd=t,check=True);objects.append(t/dest)
 out=[N]
 for opt in ('O0','O3'):
  e=t/('C-'+opt);sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-s','-'+opt,R/'flow.c',*objects,'-Wl,-z,noexecstack','-o',e],check=True);out.append(e)
 return out
def run(e,b,cwd,args=()):return sp.run([e,*args],input=b,capture_output=True,timeout=25,cwd=cwd)
def alter(b,off,v):
 x=bytearray(b);struct.pack_into('<I',x,off,v);return bytes(x)
def flip(b,off):
 x=bytearray(b);x[off]^=1;return bytes(x)
def main(dest):
 rows=[]
 def ok(label,impl='native + C-O0 + C-O3 + independent oracle'):rows.append((label,impl,'PASS'))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);heads=build(t);cwd=t/'work';cwd.mkdir()
  def case(label,b,expected=None):
   code,want=flow(b)
   if expected is not None:assert code==expected,(label,code,expected)
   for e in heads:
    p=run(e,b,cwd);assert (p.returncode,p.stdout,p.stderr)==(code,want,b''),(label,e,p.returncode,code,len(p.stdout),len(want),p.stderr)
    assert not list(cwd.iterdir()),(label,list(cwd.iterdir()))
   ok(label);return want
  req=(R/'fixtures/workflow.pzf').read_bytes();old=(R/'fixtures/original.elf').read_bytes();new=(R/'fixtures/updated.elf').read_bytes()
  assert case('canonical two-component lifecycle',req,0)==new
  reverse,revold,revnew=evidence(b'component catalog version 2',b'component catalog version 1');assert (revold,revnew)==(new,old)
  assert case('explicit reverse lifecycle',reverse,0)==old
  jail=t/'jail';jail.mkdir();f=jail/'flow';f.write_bytes(N.read_bytes());f.chmod(0o700)
  def isolated(name,b):return sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/'+name],input=b,capture_output=True,timeout=25,cwd=jail)
  for label,packet,target in [('forward',req,new),('reverse',reverse,old)]:
   p=isolated('flow',packet);assert (p.returncode,p.stdout,p.stderr)==(0,target,b''),p;ok('isolated native flow '+label,'no libraries/procfs')
  for name,blob,data in [('old',old,b'component catalog version 1'),('new',new,b'component catalog version 2'),('rollback',revnew,b'component catalog version 1')]:
   f=jail/'app';f.write_bytes(blob);f.chmod(0o700);p=isolated('app',b'');assert (p.returncode,p.stdout,p.stderr)==(0,digest(data),b''),p;f.unlink();ok('isolated application '+name,'actual digest writer + SDK SHA')
  assert set(p.name for p in jail.iterdir())=={'flow'};ok('isolated flow leaves no file','native')
  # randomized independent builds and maintenance, including changed lengths and different bytes
  rng=random.Random(2505)
  for i in range(60):
   # keeping length fixed leaves literal caller instructions unchanged; feature update only data.
   n=rng.randrange(1,513);a=rng.randbytes(n);b=rng.randbytes(n)
   if a==b:b=bytes([a[0]^1])+a[1:]
   packet,_,target=evidence(a,b)
   assert case(f'random lifecycle {i}',packet,0)==target
  packet,target=boundary();assert len(target)==1048576 and case('32 components 256 relocations 1 MiB faulting entry never executed',packet,0)==target
  # metadata mutations and truncation. Boundary fields explicit status.
  for i in range(32+56*5+24*4):case('truncated fixed '+str(i),req[:i],2 if i<32+56*5+24*4 else None)
  for i in range(32+56*5+24*4):case('fixed byte flip '+str(i),flip(req,i))
  for offset,vals in [(8,[0,33,0xffffffff]),(12,[257,0xffffffff]),(24,[0,87,2101337,0xffffffff]),(28,[0,3*1048576+1,0xffffffff]),(32,[3,0xffffffff]),(36,[1]),(88,[0xffffffff]),(92,[0,2,0xffffffff]),(96,[0,966]),(100,[0,966]),(108,[1,2]),(144,[3]),(148,[0,2])]:
   for v in vals:case(f'metadata {offset}={v}',alter(req,offset,v),2)
  pl,rl=struct.unpack_from('<II',req,24);pp=len(req)-pl-rl;rp=len(req)-rl
  for i in [0,8,12,16,20,24,56,88,pl-1]:case('patch corruption '+str(i),flip(req,pp+i),7)
  for i in [0,1,20,25,rl-1]:case('receiver corruption '+str(i),flip(req,rp+i),8)
  c,rel=layout(b'component catalog version 1')
  wrong=patch.wire(new,[(0,len(new),old)],old)
  case('patch from unrelated original',wire(c,rel,wrong,bgf(old)),7)
  bad=bytearray(new);bad[0]=0
  case('digest-valid but structurally invalid update',wire(c,rel,patch.wire(old,[(0,len(old),bytes(bad))],bytes(bad)),bgf(bytes(bad))),6)
  case('independent receiver valid but different',req[:rp]+bgf(old),8)
  case('trailing byte',req+b'x',2)
  case('oversized wire',b'x'*(7*1048576),2)
  # known stale file must not be edited or removed.
  stale=cwd/'.pzflow-received'
  for e in heads:
   stale.write_bytes(b'untouched');p=run(e,req,cwd);assert (p.returncode,p.stdout,p.stderr)==(8,b'',b'') and stale.read_bytes()==b'untouched';stale.unlink();ok('stale receiver output',e.name)
   stale.symlink_to('/dev/null');p=run(e,req,cwd);assert (p.returncode,p.stdout)==(8,b'') and stale.is_symlink();stale.unlink();ok('receiver symlink refused',e.name)
   p=run(e,req,cwd,('extra',));assert (p.returncode,p.stdout)==(1,b'');ok('arity',e.name)
   fd=os.open(cwd,os.O_RDONLY|os.O_DIRECTORY)
   try:p=sp.run([e],stdin=fd,capture_output=True,cwd=cwd,timeout=15);assert (p.returncode,p.stdout)==(3,b'')
   finally:os.close(fd)
   ok('read error',e.name)
   with open('/dev/full','wb') as f:p=sp.run([e],input=req,stdout=f,stderr=sp.PIPE,cwd=cwd,timeout=15);assert p.returncode==3
   assert not list(cwd.iterdir());ok('output failure cleanup',e.name)
   # Pipe fragments driven by communicate using a writer thread to avoid deadlocks.
   import threading
   p=sp.Popen([e],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,cwd=cwd)
   def feed():
    for i in range(0,len(req),37):p.stdin.write(req[i:i+37]);p.stdin.flush()
    p.stdin.close()
   thread=threading.Thread(target=feed);thread.start();out=p.stdout.read();err=p.stderr.read();thread.join();assert (p.wait(timeout=15),out,err)==(0,new,b'');ok('fragmented input',e.name)
 with open(dest,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(sys.argv[1])
