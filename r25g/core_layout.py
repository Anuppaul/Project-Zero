"""Native sealed executable dispatch. External packing of explicit machine bytes only."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r24a'))
from byte_layout import Image,elf,imm,emit
PIN={
 'receive':('r24a/pz-decode','0e7a34b1aa907893e64c85e57e0e1ab1960949c92a2cd18bd4720c670c716e9c'),
 'link1':('r25a/pz-link','1d1d7e472bef8cf5b4e233191afbff4ef78134d644246e00d4df5bf6965c09a7'),
 'link':('r25b/pz-link2','70b6ac324c2057a17430ffb351045fe6b5599db43c871d5a84387e306b6727cc'),
 'inspect':('r25c/pz-inspect','5510093c581afaa926c399c1266c84af935c7b88a2a8bb7f393c014166e217ae'),
 'patch':('r25d/pz-patch','3c86131dfdb401dfe7bac26a1032554c43071884ea74874bc72187cb805136bc'),
 'flow':('r25e/pz-flow','befa879f982d7571bd8a90c55cefb0572e255b11437f8cb25181a305d442c5a7'),
 'repr':('r25f/pz-repr','64a2725870cc788a3d26d618d6bb06cbc25aa741a407006cb8b2e174677b7be2')}
VERSION=b'Project Zero DBES Core 1.0.0-lab linux-x86_64\n'
def blobs():
 out={}
 for k,(path,sha) in PIN.items():
  b=(R.parent/path).read_bytes();assert hashlib.sha256(b).hexdigest()==sha;out[k]=b
 return out
def manifest():
 b=blobs();catalog=json.loads((R.parent/'r25e/catalog.json').read_text())
 return dict(name='Project Zero DBES Core',version='1.0.0-lab',target='Linux x86-64, 4 KiB pages',commands={'version':'none','catalog':'none','link1':'PZLAY01','link':'PZLAY02','inspect':'ELF/PZINS01','patch':'PZPAT01','receive OUTPUT':'PZ-BGF/1','flow':'PZFLOW1','encode':'raw <=1MiB','decode':'PZIRP01','build':'PZIRP01 containing PZFLOW1 <=1MiB'},embedded_tools=[dict(role=k,path=p,sha256=s,size=len(b[k])) for k,(p,s) in PIN.items()],components=catalog['components'],runtime={'shared_libraries':[],'python':False,'requires':['Linux x86-64 syscalls','memfd_create','file seals','execveat AT_EMPTY_PATH','fork/wait4','4 KiB page profile','trusted private working directory for flow/build and trusted fresh output for receive'],'not_required':['procfs','compiler','assembler','shell']},profile='bounded functional lab; not production or arbitrary ELF/code safety')
def manifest_bytes():return (json.dumps(manifest(),indent=2)+'\n').encode()
def layout():
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);neg=lambda s:j('0f88',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 def rip(op,l):j(op,l)
 b=blobs();commands=['version','catalog','link1','link','inspect','patch','receive','flow','encode','decode','build']
 h('fc 4989e7 48833c2402');j('0f82','usage');h('48833c2403');j('0f87','usage')
 # argc check for subcommand and exact byte-string compare.
 for cmd in commands:
  h('498b7710');rip('488d3d','name.'+cmd);call('eq');h('85c0');nz('cmd.'+cmd)
 go('usage')
 for cmd in commands:
  L('cmd.'+cmd);h('49833f'+('03' if cmd=='receive' else '02'));nz('usage')
  if cmd in ('version','catalog'):
   rip('488d35',cmd+'.data');h('ba'+imm(len(VERSION if cmd=='version' else manifest_bytes()))+' bf01000000');call('writeall');h('85c0');nz('setup');h('31ff');go('exit')
   continue
  # Verify standard FDs; sealed tool descriptors must never collide with them.
  for fd in range(3):
   h('bf'+imm(fd)+' be01000000');sc(72);h('4885c0');neg('setup')
  # argv scratch, common argv0
  h('4883ec20');rip('488d05','tool.name');h('48890424 48c744240800000000 48c744241000000000')
  if cmd=='build':go('build');continue
  if cmd=='receive':h('498b4718 4889442408')
  if cmd in ('encode','decode'):
   rip('488d05','repr.e' if cmd=='encode' else 'repr.d');h('4889442408')
  role='repr' if cmd in ('encode','decode') else cmd
  rip('488d3d','blob.'+role);h('be'+imm(len(b[role]))+' 4889e2');go('exec.tool')
 L('build')
 # Decoded input memfd. Child executes repr d, parent seals the exact result then execs flow.
 rip('488d3d','tool.name');h('be03000000');sc(319);h('4885c0');neg('setup');h('4189c6')
 sc(57);h('4885c0');neg('setup');z('build.child');h('4189c5')
 L('build.wait');h('4489ef 488d742418 31d2 4531d2');sc(61);h('4883f8fc');z('build.wait');h('4885c0');neg('setup')
 h('8b442418 a87f');nz('setup');h('c1e808 85c0');z('build.ready');h('83f804');j('0f87','setup');h('8d7840');go('exit')
 L('build.ready');h('4489f7 be09040000 ba0f000000');sc(72);h('4885c0');neg('setup')
 h('4489f7 31f6 31d2');sc(8);h('4885c0');neg('setup')
 h('4489f7 31f6');sc(33);h('4885c0');neg('setup')
 h('4489f7');sc(3)
 rip('488d3d','blob.flow');h('be'+imm(len(b['flow']))+' 4889e2');go('exec.tool')
 L('build.child');h('4489f7 be01000000');sc(33);h('4885c0');neg('setup')
 rip('488d05','repr.d');h('4889442408')
 rip('488d3d','blob.repr');h('be'+imm(len(b['repr']))+' 4889e2');go('exec.tool')
 # exec.tool(rdi exact blob, esi length, rdx argv); no return
 L('exec.tool');h('4989fc 4189f5 4989d6');rip('488d3d','tool.name');h('be03000000');sc(319);h('4885c0');neg('setup');h('89c3 89c7 4c89e6 4489ea');call('writeall');h('85c0');nz('setup')
 h('89df be09040000 ba0f000000');sc(72);h('4885c0');neg('setup')
 h('89df');rip('488d35','empty');h('4c89f2 4531d2 41b800100000');sc(322);go('setup')
 L('eq');h('8a06 3a07');nz('eq.no');h('84c0');z('eq.yes');h('48ffc6 48ffc7');go('eq')
 L('eq.no');h('31c0 c3');L('eq.yes');h('b801000000 c3')
 L('writeall');h('4885d2');z('write.done')
 L('write.loop');sc(1);h('4883f8fc');z('write.loop');h('4885c0');j('0f8e','write.bad');h('4801c6 4829c2');nz('write.loop')
 L('write.done');h('31c0 c3');L('write.bad');h('b801000000 c3')
 L('usage');h('bf01000000');go('exit');L('setup');h('bf7d000000')
 L('exit');sc(60);h('0f0b')
 for cmd in commands:L('name.'+cmd);a.b.extend(cmd.encode()+b'\0')
 for name,data in [('tool.name',b'pz-core-tool\0'),('repr.e',b'e\0'),('repr.d',b'd\0'),('empty',b'\0'),('version.data',VERSION),('catalog.data',manifest_bytes())]:
  L(name);a.b.extend(data)
 for role,data in b.items():L('blob.'+role);a.b.extend(data)
 return elf(a.finish())
if __name__=='__main__':emit(sys.argv[1],layout())
