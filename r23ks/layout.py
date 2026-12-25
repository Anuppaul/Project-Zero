"""Literal native deployment dispatcher and fixed binary report consumers."""
import hashlib,importlib.util,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
s=importlib.util.spec_from_file_location('_kh',ROOT/'r23kh/layout.py');KH=importlib.util.module_from_spec(s);s.loader.exec_module(KH)
I,imm=KH.Image,KH.imm
PINS={
 'kq':('r23kq/kit-install-native',26273,'eca4c4e940a89d30e8b42e4a447d1efc40411164c9cdccafa5bb686899222baa'),
 'kr':('r23kr/recover-native',9100,'5a052e9680d4179d5f174af3a63e6af89d03cad5fb4c17fd98ed395521958071')}
DISPATCH={**{x:'kq' for x in ('stage','publish','inspect')},**{x:'kr' for x in ('inventory',*(f'retain-{i}' for i in range(3)),*(f'restore-{i}' for i in range(3)))}}
GUARDS={'guard-stage':0,**{f'guard-retained-{i}':i+2 for i in range(3)}}
LOCAL=('version','describe',*GUARDS)
VERSION=b'Project Zero deployment lab 1.0.0\n'
MAGIC=b'PZKR001\0'
NAMES=('stage','published','retained-0','retained-1','retained-2')
STATES=('ABSENT','EXACT','UNVERIFIED','UNSAFE')
def components():return {k:KH.pinned(*v) for k,v in PINS.items()}
def layout(probe=None):
 assert probe in (None,'sealed')
 p=components();a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);neg=lambda s:j('0f88',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sysc(n):h('b8'+imm(n)+' 0f05')
 def zero():h('4885c0');nz('bad')
 def putq(o):h('49898424'+imm(o))
 def put(o):h('41898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def set(o,n):h('41c78424'+imm(o)+imm(n))
 def cmp(o,n):h('4181bc24'+imm(o)+imm(n))
 def ptr(o,s):j('488d05',s);putq(o)
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 ARGV,ENV,FD,MODE,ST,MASK,READLEN,REPORT=0,24,32,36,64,208,216,256
 h('4989e7 4881ec00020000 4989e4 fc 4c89e7 31c0 b940000000 f348ab')
 h('49833f02');nz('bad')
 cmds=list(DISPATCH)+list(LOCAL)
 for i,cmd in enumerate(cmds):
  h('498b7710');j('488d3d','arg.'+cmd);h('b9'+imm(len(cmd)+1)+' f3a6');nz('next.'+cmd)
  set(MODE,i)
  if cmd in DISPATCH:ptr(ARGV,'name.'+DISPATCH[cmd]);ptr(ARGV+8,'arg.'+cmd);go('dispatch')
  else:go('local')
  L('next.'+cmd)
 go('bad')
 L('dispatch')
 for fd in range(4):h('bf'+imm(fd)+' be01000000 31d2');sysc(72);h('4885c0');neg('bad')
 h('bf03000000');rsi(ST);sysc(5);zero();cmp(ST+24,0o40700);nz('bad');sysc(107);h('413b8424'+imm(ST+28));nz('bad')
 h('bf03000000 be02000000 31d2');sysc(72);zero()
 h('bf04000000 beffffffff 31d2');sysc(436);zero()
 j('488d3d','memname');h('be13000000');sysc(319);h('4885c0');neg('bad');put(FD)
 cmp(MODE,3);j('0f83','select.kr')
 j('4c8d2d','image.kq');h('41be'+imm(len(p['kq'])));go('image.write')
 L('select.kr');j('4c8d2d','image.kr');h('41be'+imm(len(p['kr'])))
 L('image.write');call('write')
 edi(FD);h('be40010000');sysc(91);zero();edi(FD);h('be09040000 ba3f000000');sysc(72);zero();edi(FD);h('be0a040000 31d2');sysc(72);h('83f83f');nz('bad')
 if probe=='sealed':sysc(39);h('89c7 be13000000');sysc(62);zero()
 edi(FD);j('488d35','empty');h('498d9424'+imm(ARGV)+' 4d8d9424'+imm(ENV)+' 41b800100000');sysc(322);go('bad')
 L('local')
 for fd in range(3):h('bf'+imm(fd)+' be01000000 31d2');sysc(72);h('4885c0');neg('bad')
 h('bf03000000 beffffffff 31d2');sysc(436);zero()
 h('49c78424'+imm(MASK)+imm(0x1000)+' 31ff');rsi(MASK);h('31d2 41ba08000000');sysc(14);zero();set(FD,1)
 def emit(label,b):j('4c8d2d',label);h('41be'+imm(len(b)));call('write')
 cmp(MODE,len(DISPATCH));nz('read.report');emit('version',VERSION);go('success')
 L('read.report');get(READLEN);h('498db404'+imm(REPORT)+' baa9000000 29c2 31ff 31c0 0f05 4883f8fc');z('read.report');h('4885c0');neg('bad');z('read.done');h('41018424'+imm(READLEN));cmp(READLEN,168);j('0f87','bad');go('read.report')
 L('read.done');cmp(READLEN,168);nz('bad');rsi(REPORT);j('488d3d','magic');h('b908000000 f3a6');nz('bad')
 for i in range(5):
  off=REPORT+8+32*i
  cmp(off+4,0);nz('bad');cmp(off,3);j('0f87','bad');cmp(off,0);nz('present.'+str(i))
  for o in (8,16,24):getq(off+o);h('4885c0');nz('bad')
  go('validated.'+str(i));L('present.'+str(i));cmp(off,3);z('validated.'+str(i));cmp(off+24,0o40700);nz('bad')
  L('validated.'+str(i))
 cmp(MODE,len(DISPATCH)+1);nz('guard')
 for i,name in enumerate(NAMES):
  emit('name.report.'+str(i),(name+' ').encode())
  for n,state in enumerate(STATES):
   cmp(REPORT+8+32*i,n);nz('state.next.'+str(i)+'.'+str(n));emit('state.'+str(n),(state+'\n').encode());go('state.end.'+str(i));L('state.next.'+str(i)+'.'+str(n))
  go('bad');L('state.end.'+str(i))
 go('success')
 L('guard')
 for i,(cmd,idx) in enumerate(GUARDS.items(),len(DISPATCH)+2):
  cmp(MODE,i);nz('guard.next.'+cmd);off=REPORT+8+32*idx;cmp(off,0);z('bad');cmp(off,3);z('bad')
  h('4d8dac24'+imm(off+8)+' 41be10000000');call('write');go('success');L('guard.next.'+cmd)
 go('bad')
 L('success');h('31ff');go('exit');L('bad');h('bf01000000');L('exit');sysc(60);h('0f0b')
 L('write');h('4585f6');z('write.done');edi(FD);h('4c89ee 4489f2');sysc(1);h('4883f8fc');z('write');h('4885c0');j('0f8e','bad');h('4901c5 4129c6');go('write')
 L('write.done');h('c3')
 for cmd in cmds:L('arg.'+cmd);a.b.extend(cmd.encode()+b'\0')
 for k,(path,_,_) in PINS.items():L('name.'+k);a.b.extend(path.rsplit('/',1)[1].encode()+b'\0')
 for i,n in enumerate(NAMES):L('name.report.'+str(i));a.b.extend((n+' ').encode())
 for i,n in enumerate(STATES):L('state.'+str(i));a.b.extend((n+'\n').encode())
 L('version');a.b.extend(VERSION);L('magic');a.b.extend(MAGIC);L('memname');a.b.extend(b'pz-deploy-component\0');L('empty');a.b.append(0)
 for k,b in p.items():L('image.'+k);a.b.extend(b)
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'deploy-native';b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
