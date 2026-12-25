"""Independent reference, matched C baselines, executable linked fixtures."""
import asyncio,csv,hashlib,json,os,random,stat,struct,subprocess as sp,sys,tempfile
from pathlib import Path
from reference import wire,link,MAX
from fixtures import requests
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r24b'))
from client import params,result
from mcp import ClientSession
from mcp.client.stdio import stdio_client
N=R/'pz-link'
def build(t):
 heads=[N]
 for opt in ('O0','O3'):
  e=t/('C-'+opt);sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-s','-'+opt,R/'link.c','-o',e],check=True);heads.append(e)
 return heads
def run(e,b,args=()):return sp.run([e,*args],input=b,capture_output=True,timeout=10)
def change(b,off,val):
 x=bytearray(b);struct.pack_into('<I',x,off,val);return bytes(x)
async def mcp_saved(b,root):
 m=dict(version='PZ-BGF/1',target='linux-x86_64-elf',size=len(b),records=['h'+b[i:i+64].hex() for i in range(0,len(b),64)])
 async with stdio_client(params(root)) as (read,write):
  async with ClientSession(read,write) as s:
   await s.initialize();assert result(await s.call_tool('pz_contract'))['receiver']=='R24-A native pz-decode'
   d=result(await s.call_tool('pz_validate',{'manifest':m}));assert d['sha256']==hashlib.sha256(b).hexdigest() and not d['executed']
   d=result(await s.call_tool('pz_save',{'manifest':m,'sha256':d['sha256']}));p=Path(d['path']);assert p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==0o600 and not d['executed'];return p
def main(dest):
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
   ok(label,'native + C-O0 + C-O3 + independent reference')
   return want
  for name,req,want in requests():
   b=case('fixture '+name,req,True);assert (R/'fixtures'/f'{name}.pzl').read_bytes()==req and (R/'fixtures'/f'{name}.expected').read_bytes()==want
   exe=t/name;exe.write_bytes(b);exe.chmod(0o700)
   r=run(exe,b'');assert (r.returncode,r.stdout,r.stderr)==(0,want,b'');ok('actual executed '+name,'native ELF')
   jail=t/('jail-'+name);jail.mkdir();p=jail/'app';p.write_bytes(b);p.chmod(0o700)
   r=sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/app'],capture_output=True,timeout=10);assert (r.returncode,r.stdout,r.stderr)==(0,want,b'');ok('no-library no-procfs isolated '+name,'native ELF')
   assert (R/'fixtures'/f'{name}.elf').read_bytes()==b;ok('retained exact '+name,'native ELF')
   if name=='sha256':
    out=t/'mcp';out.mkdir(mode=0o700);saved=asyncio.run(mcp_saved(b,out));assert saved.read_bytes()==b;ok('linked SDK artifact through R24-B actual MCP save','MCP/native receiver')
  rng=random.Random(2501)
  for i in range(180):
   cs=[];rs=[]
   n=rng.randrange(1,12)
   for k in range(n):
    ln=rng.randrange(16,513);b=bytearray(rng.randbytes(ln));a=1<<rng.randrange(0,9)
    for o in range(0,ln-7,16):
     if rng.randrange(3)==0:
      kind=rng.choice([1,2]);w=4 if kind==1 else 8;b[o:o+w]=bytes(w);rs.append((k,o,rng.randrange(n),0,kind,0))
    cs.append((bytes(b),a))
   rs=rs[:256];entry=(rng.randrange(n),0);raw=wire(cs,rs,entry)
   case('random layout '+str(i),raw,True)
   case('random size mismatch '+str(i),change(raw,24,sum(len(b) for b,a in cs)+1),False)
  hello=(R/'fixtures/hello.pzl').read_bytes()
  for i in range(len(hello)):
   b=bytearray(hello);b[i]^=1<<(i%8);case('single bit mutation '+str(i),bytes(b))
  for i in range(len(hello)):case('truncated '+str(i),hello[:i],False)
  for off,vals in [(8,[0,33,0xffffffff]),(12,[257,0xffffffff]),(16,[3,0xffffffff]),(20,[24,0xffffffff]),(24,[0,MAX+1,0xffffffff]),(28,[1]),(32,[0,MAX+1,0xffffffff]),(36,[0,3,8192,0xffffffff])]:
   for val in vals:case(f'bad header/descriptor {off}={val}',change(hello,off,val),False)
  for off,vals in [(56,[3,0xffffffff]),(60,[0xffffffff,23]),(64,[3,0xffffffff]),(68,[6,0xffffffff]),(72,[0,3,0xffffffff]),(76,[1])]:
   for val in vals:case(f'bad relocation {off}={val}',change(hello,off,val),False)
  for label,b in [('trailing',hello+b'x'),('overlap',wire([(bytes(32),1)],[(0,0,0,0,2,0),(0,4,0,0,1,0)])),('unsorted',wire([(bytes(32),1)],[(0,8,0,0,2,0),(0,0,0,0,1,0)])),('nonzero placeholder',wire([(b'\x01'+bytes(15),1)],[(0,0,0,1,1,0)])),('short source',wire([(bytes(3),1)],[(0,0,0,0,1,0)])),('oversize align padding',wire([(bytes(MAX-176),4096)])),('oversize wire',b'x'*0x102001)]:
   case(label,b,False)
  case('max output exactly 1 MiB',wire([(bytes(MAX-176),1)]),True)
  case('max 32 components',wire([(b'x',4096)]*32,entry=(31,0)),True)
  case('max 256 relocations',wire([(bytes(2048),1)],[(0,i*8,0,0,2,0) for i in range(256)]),True)
  for e in heads:
   r=run(e,hello,('extra',));assert (r.returncode,r.stdout)==(1,b'');ok('arity',e.name)
   fd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
   try:r=sp.run([e],stdin=fd,capture_output=True,timeout=10);assert (r.returncode,r.stdout)==(3,b'')
   finally:os.close(fd)
   ok('read error',e.name)
   with open('/dev/full','wb') as f:r=sp.run([e],input=hello,stdout=f,stderr=sp.PIPE,timeout=10);assert r.returncode==3
   ok('write error',e.name)
   p=sp.Popen([e],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
   for i in range(0,len(hello),3):p.stdin.write(hello[i:i+3]);p.stdin.flush()
   p.stdin.close();p.stdin=None;o,err=p.communicate(timeout=10);assert (p.returncode,o,err)==(0,link(hello),b'');ok('fragmented pipe',e.name)
 with dest.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(Path(sys.argv[1]))
