"""Literal x86-64 sealed same-PID lifecycle dispatcher; no compiler/assembler."""
import hashlib,importlib.util,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('_kh',ROOT/'r23kh/layout.py');KH=importlib.util.module_from_spec(spec);spec.loader.exec_module(KH)
I,imm=KH.Image,KH.imm
PINS={
 'kj':('r23kj/install-native',79772,'ab645295ac9189a99ae7dd6fe679ae9414a846b03b1b204a42af0b2b900f508f'),
 'kd':('r23kd/lifecycle-native',16253,'25b75d37a2ce72692769ff8ca6b7e30f167e6c57658997472106e06c850acc6d'),
 'km':('r23km/inventory-native',186612,'3079ff279aa9f98150d71bda6629ac8d93c77bb378be6bdcdb22256ecd9afba5'),
 'kl':('r23kl/quarantine-native',187164,'8d158ed579a278621d7f8913b1d1e48254bc595653be3bc1b1f09349e9611bd1'),
 'kn':('r23kn/restore-native',187676,'9231a60de7acd2197dfe257cd42af6510c5c862b986a631171ca6715e9b0ed85')}
# Command, count of user payload arguments, component, literal leading child arguments.
COMMANDS=[
 ('install',1,'kj',('install',)),('recover-install',0,'kj',('recover',)),
 ('status',0,'kd',('.','status')),('recover-state',0,'kd',('.','recover')),
 ('activate',2,'kd',('.','activate')),('rollback',1,'kd',('.','rollback')),
 ('inventory',0,'km',()),('quarantine',2,'kl',()),('inspect-quarantine',2,'kl',('inspect',)),
 ('restore',2,'kn',()),('inspect-restore',1,'kn',('inspect',))]
def components():
 full={k:KH.pinned(*v) for k,v in PINS.items()}
 shared=full['km'][-173631:]
 assert all(full[k].endswith(shared) for k in ('km','kl','kn'))
 prefix={k:(v[:-len(shared)] if k in ('km','kl','kn') else v) for k,v in full.items()}
 assert all(prefix[k]+(shared if k in ('km','kl','kn') else b'')==v for k,v in full.items())
 return prefix,shared
def layout(probe=None):
 assert probe in (None,'sealed')
 p,shared=components();a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);neg=lambda s:j('0f88',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def syscall(n):h('b8'+imm(n)+' 0f05')
 def zero():h('4885c0');nz('bad')
 def save(o):h('49898424'+imm(o))
 def get(o):h('498b8424'+imm(o))
 def ptr(o,s):j('488d05',s);save(o)
 def edi(o):h('418bbc24'+imm(o))
 def addr(o,reg='rsi'):h(('498db424' if reg=='rsi' else '498d9424' if reg=='rdx' else '4d8d9424')+imm(o))
 ARGV,ENV,FD,MODE,ST=0,64,72,80,96
 # Original initial stack retained in r15. Zero 512-byte private frame.
 h('4989e7 4881ec00020000 4989e4 fc 4c89e7 31c0 b940000000 f348ab')
 h('49833f02');j('0f82','bad');h('498b7710')
 # Safe byte-at-a-time matching stops on first mismatch including early NUL; no prefix match.
 for i,(cmd,n,k,leading) in enumerate(COMMANDS):
  L('cmd.'+str(i));h('498b7710');j('488d3d','str.'+cmd);h('b9'+imm(len(cmd)+1)+' f3a6');nz('cmd.'+str(i+1))
  h('49833f'+f'{n+2:02x}');nz('bad')
  ptr(ARGV,'name.'+k)
  off=8
  for arg in leading:ptr(ARGV+off,'str.'+arg);off+=8
  for x in range(n):
   h('498b87'+imm(24+8*x));save(ARGV+off);off+=8
  # Null already present from zero frame.
  h('41c78424'+imm(MODE)+imm(list(PINS).index(k)));go('authorize')
 L('cmd.'+str(len(COMMANDS)));go('bad')
 L('authorize')
 for fd in range(4):
  h('bf'+imm(fd)+' be01000000 31d2');syscall(72);h('4885c0');neg('bad')
 # Enforce already-authorized directory; no path resolution by wrapper.
 h('bf03000000');addr(ST);syscall(5);zero()
 h('4181bc24'+imm(ST+24)+imm(0o40700));nz('bad')
 syscall(107);h('413b8424'+imm(ST+28));nz('bad')
 # Clear CLOEXEC on FD3 for FD-native payloads, close all other inherited descriptors.
 h('bf03000000 be02000000 31d2');syscall(72);zero()
 h('bf04000000 beffffffff 31d2');syscall(436);zero()
 # KD path ABI is adapted by fchdir(authority); its argv parent is fixed ".".
 h('4183bc24'+imm(MODE)+'01');nz('create');h('bf03000000');syscall(81);zero()
 L('create');j('488d3d','memname');h('be13000000');syscall(319);h('4885c0');neg('bad');save(FD)
 for i,k in enumerate(PINS):
  h('4183bc24'+imm(MODE)+f'{i:02x}');nz('image.next.'+k)
  j('4c8d2d','image.'+k);h('41be'+imm(len(p[k])));call('write')
  if k in ('km','kl','kn'):j('4c8d2d','shared');h('41be'+imm(len(shared)));call('write')
  go('seal');L('image.next.'+k)
 go('bad')
 L('seal');edi(FD);h('be40010000');syscall(91);zero()
 edi(FD);h('be09040000 ba3f000000');syscall(72);zero()
 edi(FD);h('be0a040000 31d2');syscall(72);h('83f83f');nz('bad')
 if probe=='sealed':syscall(39);h('89c7 be13000000');syscall(62);zero()
 # FD3 is not needed by legacy KD after fchdir. Do not expose it unnecessarily.
 h('4183bc24'+imm(MODE)+'01');nz('exec');h('bf03000000');syscall(3);zero()
 L('exec');edi(FD);j('488d35','empty');addr(ARGV,'rdx');addr(ENV,'r10');h('41b800100000');syscall(322)
 # execveat never returns on success; no retries or fallback.
 L('bad');h('bf01000000 b83c000000 0f05 0f0b')
 L('write');h('4585f6');z('write.done');edi(FD);h('4c89ee 4489f2');syscall(1);h('4883f8fc');z('write');h('4885c0');j('0f8e','bad');h('4901c5 4129c6');go('write')
 L('write.done');h('c3')
 strings=set(c for c,_,_,_ in COMMANDS)|{x for _,_,_,xs in COMMANDS for x in xs}
 for s in sorted(strings):L('str.'+s);a.b.extend(s.encode()+b'\0')
 for k,(path,_,_) in PINS.items():L('name.'+k);a.b.extend(path.rsplit('/',1)[1].encode()+b'\0')
 L('memname');a.b.extend(b'pz-sdk-component\0');L('empty');a.b.append(0)
 for k,b in p.items():L('image.'+k);a.b.extend(b)
 L('shared');a.b.extend(shared)
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'sdk-native';b=layout();p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
