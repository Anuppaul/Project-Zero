"""Independent bounded format oracle, actual kernel permission tests and MCP save."""
import asyncio,csv,hashlib,os,random,resource,stat,struct,subprocess as sp,sys,tempfile
from pathlib import Path
from reference import wire,link,MAX
from fixtures import requests,comp
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r24b'))
from client import params,result
from mcp import ClientSession
from mcp.client.stdio import stdio_client
N=R/'pz-link2'
def build(t):
 heads=[N]
 for opt in ('O0','O3'):
  e=t/('C-'+opt);sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-s','-'+opt,R/'link.c','-o',e],check=True);heads.append(e)
 return heads
def run(e,b,args=()):return sp.run([e,*args],input=b,capture_output=True,timeout=10)
def change(b,off,val):
 x=bytearray(b);struct.pack_into('<I',x,off,val);return bytes(x)
async def mcp_saved(b,root):
 m=dict(version='PZ-BGF/1',target='linux-x86_64-elf',size=len(b),records=['h'+b[i:i+512].hex() for i in range(0,len(b),512)])
 async with stdio_client(params(root)) as (read,write):
  async with ClientSession(read,write) as s:
   await s.initialize();assert result(await s.call_tool('pz_contract'))['receiver']=='R24-A native pz-decode'
   d=result(await s.call_tool('pz_validate',{'manifest':m}));assert d['sha256']==hashlib.sha256(b).hexdigest() and not d['executed']
   d=result(await s.call_tool('pz_save',{'manifest':m,'sha256':d['sha256']}));p=Path(d['path']);assert p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==0o600 and not d['executed']
   return p
def structural(b):
 ph=[struct.unpack_from('<IIQQQQQQ',b,64+56*i) for i in range(4)]
 assert struct.unpack_from('<H',b,56)==(4,) and ph[3]==(0x6474e551,6,0,0,0,0,0,16)
 prev=0
 for i,p in enumerate(ph[:3]):
  typ,flags,off,va,pa,fs,ms,align=p
  if not typ:assert p==(0,)*8;continue
  assert typ==1 and flags==(5,4,6)[i] and align==4096 and va==pa==0x400000+off and off%4096==0
  assert off>=prev and fs<=ms and off+fs<=len(b) and off+ms<=MAX
  prev=(off+ms+4095)&-4096
 entry=struct.unpack_from('<Q',b,24)[0];assert ph[0][3]<=entry<ph[0][3]+ph[0][5]
def main(dest):
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 assert os.sysconf('SC_PAGE_SIZE')==4096
 rows=[]
 def ok(case,impl):rows.append((case,impl,'PASS'))
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);heads=build(t)
  def case(label,b,valid=None):
   try:want=link(b);code=0
   except ValueError:want=b'';code=2
   if valid is not None:assert valid==(code==0),(label,code)
   for e in heads:
    r=run(e,b);assert (r.returncode,r.stdout,r.stderr)==(code,want,b''),(label,e,r.returncode,code,len(r.stdout),len(want))
   if code==0:structural(want)
   ok(label,'native + C-O0 + C-O3 + reference')
   return want
  for name,b,code,want in requests():
   image=case('fixture '+name,b,True);assert (R/'fixtures'/f'{name}.pzl').read_bytes()==b and (R/'fixtures'/f'{name}.elf').read_bytes()==image
   exe=t/name;exe.write_bytes(image);exe.chmod(0o700);r=run(exe,b'');assert (r.returncode,r.stdout,r.stderr)==(code,want,b''),(name,r)
   ok('kernel execution '+name,'SIGSEGV expected' if code<0 else 'native ELF')
   jail=t/('jail-'+name);jail.mkdir();p=jail/'app';p.write_bytes(image);p.chmod(0o700)
   r=sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/app'],capture_output=True,timeout=10);assert (r.returncode,r.stdout)==(code,want),(name,r)
   ok('isolated '+name,'no-library no-procfs chroot')
   if name=='sdk-sha256':
    out=t/'mcp';out.mkdir(mode=0o700);saved=asyncio.run(mcp_saved(image,out));assert saved.read_bytes()==image;ok('actual MCP digest-bound save','native receiver')
  rng=random.Random(2502)
  for i in range(240):
   n=rng.randrange(1,14);kinds=sorted([0]+[rng.randrange(3) for _ in range(n-1)])
   cs=[];rs=[]
   for k,cls in enumerate(kinds):
    ln=rng.randrange(16,300);ms=ln
    if k==n-1 and cls==2 and i%2==0:
     ms+=rng.randrange(1,8192)
     if i%4==0:ln=0
    b=bytearray(rng.randbytes(ln));a=1<<rng.randrange(13)
    for o in range(0,ln-7,16):
     if rng.randrange(4)==0:
      kind=rng.choice([1,2]);w=4 if kind==1 else 8;b[o:o+w]=bytes(w);rs.append((k,o,rng.randrange(n),0,kind,0))
    cs.append((bytes(b),ms,a,cls))
   rs=rs[:256];entry=(rng.choice([i for i,k in enumerate(kinds) if k==0]),0);raw=wire(cs,rs,entry)
   case('random layout '+str(i),raw,True)
   case('random wrong size '+str(i),change(raw,24,sum(len(b) for b,*_ in cs)+1),False)
  raw=(R/'fixtures/all-segments.pzl').read_bytes()
  for i in range(len(raw)):
   b=bytearray(raw);b[i]^=1<<(i%8);case('single bit mutation '+str(i),bytes(b))
  for i in range(len(raw)):case('truncated '+str(i),raw[:i],False)
  for off,vals in [(8,[0,33,0xffffffff]),(12,[257,0xffffffff]),(16,[4,0xffffffff,1,2,3]),(20,[0xffffffff]),(24,[0,MAX+1,0xffffffff]),(28,[1]),(32,[MAX+1,0xffffffff]),(36,[0,MAX+1,0xffffffff]),(40,[0,3,8192,0xffffffff]),(44,[1,2,3,0xffffffff]),(60,[3]),(76,[0]),(92,[0,1,3])]:
   for val in vals:case(f'bad field {off}={val}',change(raw,off,val),False)
  cs=[comp(bytes(32)),comp(bytes(16),1),comp(bytes(16),2,mem=8192)]
  negatives=[('trailing',raw+b'x'),('R25A magic',raw.replace(b'PZLAY02',b'PZLAY01',1)),('no RX',wire([comp(b'x',1)])),
   ('BSS in RX',wire([comp(b'x',0,mem=8)])),('BSS in R',wire([comp(b'x'),comp(b'x',1,mem=8)])),
   ('BSS not final',wire([comp(b'x'),comp(b'',2,mem=8),comp(b'x',2)])),
   ('class reversed',wire([comp(b'x'),comp(b'x',2),comp(b'x',1)])),
   ('entry R',wire(cs,entry=(1,0))),('entry RW',wire(cs,entry=(2,0))),
   ('source in BSS',wire(cs,[(2,16,0,0,1,0)])),('source crosses BSS',wire(cs,[(2,12,0,0,2,0)])),
   ('target at end',wire(cs,[(0,0,2,8192,1,0)])),('target outside',wire(cs,[(0,0,1,0xffffffff,1,0)])),
   ('overlap',wire(cs,[(0,0,1,0,2,0),(0,4,2,0,1,0)])),('unsorted',wire(cs,[(0,8,1,0,2,0),(0,0,2,0,1,0)])),
   ('nonzero placeholder',wire([comp(b'\x01'+bytes(15))],[(0,0,0,1,1,0)])),('short source',wire([comp(bytes(3))],[(0,0,0,0,1,0)])),
   ('invalid kind',wire(cs,[(0,0,1,0,3,0)])),('reserved reloc',wire(cs,[(0,0,1,0,1,1)])),
   ('memory bound',wire([comp(bytes(1)),comp(b'',2,mem=MAX)])),('file bound',wire([comp(bytes(MAX-288+1))])),
   ('alignment overflow',wire([comp(bytes(MAX-288),align=4096)])),('oversize wire',b'x'*0x102001)]
  for label,b in negatives:case(label,b,False)
  case('exact 1 MiB file',wire([comp(bytes(MAX-288))]),True)
  case('exact 1 MiB mapped extent',wire([comp(bytes(1)),comp(b'',2,mem=MAX-4096)]),True)
  case('32 components',wire([comp(b'x',0)]*10+[comp(b'x',1)]*10+[comp(b'x',2)]*12),True)
  case('256 cross relocations',wire([comp(bytes(2048)),comp(b'',2,mem=1)],[(0,i*8,1,0,2,0) for i in range(256)]),True)
  case('R absent',wire([comp(b'x'),comp(b'x',2)]),True)
  case('RW absent',wire([comp(b'x'),comp(b'x',1)]),True)
  case('RX only',wire([comp(b'x')]),True)
  case('target last BSS byte',wire(cs,[(0,0,2,8191,1,0)]),True)
  case('backward cross-class relocation',wire(cs,[(2,0,0,0,2,0)]),True)
  for e in heads:
   r=run(e,raw,('extra',));assert (r.returncode,r.stdout)==(1,b'');ok('arity',e.name)
   fd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
   try:r=sp.run([e],stdin=fd,capture_output=True,timeout=10);assert (r.returncode,r.stdout)==(3,b'')
   finally:os.close(fd)
   ok('read error',e.name)
   with open('/dev/full','wb') as f:r=sp.run([e],input=raw,stdout=f,stderr=sp.PIPE,timeout=10);assert r.returncode==3
   ok('write error',e.name)
   p=sp.Popen([e],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
   for i in range(0,len(raw),3):p.stdin.write(raw[i:i+3]);p.stdin.flush()
   p.stdin.close();p.stdin=None;o,err=p.communicate(timeout=10);assert (p.returncode,o,err)==(0,link(raw),b'');ok('fragmented pipe',e.name)
 with dest.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(Path(sys.argv[1]))
