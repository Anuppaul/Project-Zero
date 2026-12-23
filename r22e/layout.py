"""Direct literal x86-64 application; embeds unchanged native bootstrap."""
import importlib.util,pathlib,struct,sys,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
# Prior module imports its own resolver by name.
sys.path.insert(0,str(ROOT.parent/'r22d2'))
from fixtures import bootstrap_image,d1,Image
MAX=1048576
def build(role):
 boot,bl=bootstrap_image();sdk,sl=d1.component();a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);bad='fail'
 def check():h('85c0');nz(bad)
 def call(name):h('488d85'+struct.pack('<I',sl['sdk.'+name]).hex()+' ffd0')
 def span(name,offset,length):
  h('4889e7 488d7424'+f'{offset:02x}'+' ba'+struct.pack('<I',length).hex());call(name);check()
 def eof():h('4889e7');call('eof');check()
 def shutdown():h('b830000000 4489e7 be01000000 0f05 4885c0');nz(bad)
 def header(t):h('c7442420505a4531 c7442424'+f'01{t:02x}0000'+' 4c89742428')
 def valid_header(t):h('817c2420505a4531');nz(bad);h('817c2424'+f'01{t:02x}0000');nz(bad)
 def digest():h('4c89ef 4c89f6');j('e8','digest');h('4889442438')
 def io_chunks(name):
  L('chunks');h('4531ff')
  L('chunks.loop');h('4d39f7');z('chunks.done')
  h('4c89f2 4c29fa 48c7c000100000 4839c2 480f47d0 4889542440')
  h('4889e7 4b8d743d00');call(name);check()
  h('4c037c2440');j('e9','chunks.loop')
  L('chunks.done')
 # fd argument, optional mode. Use r12d fd, r15d temporary mode before bootstrap.
 h('4531ff 48833c2402');z('args.fd')
 h('48833c2403');nz(bad);h('488b442418 80780100');nz(bad)
 h('803862');z('args.bound');h('803866');nz(bad);h('41bf02000000');j('e9','args.fd')
 L('args.bound');h('41bf01000000')
 L('args.fd');h('488b7c2410');j('e8','parsefd');h('83f803');j('0f8c',bad)
 h('4189c4 4889e7 4489fe');j('e8','boot');h('4885c0');z('boot.fail');h('4889c5')
 # Map bounded 1 MiB+1 buffer RW; preserve across SDK calls. Stack context, 24-byte header, hash, count.
 h('b809000000 31ff be01001000 ba03000000 41ba22000000 49c7c0ffffffff 4531c9 0f05 4885c0');j('0f88',bad)
 h('4989c5 4883ec50 4531f6')
 if role=='client':
  # collect source before SDK init; exact upper bound checked including extra byte.
  L('source.loop');h('31c0 31ff 4b8d743500 ba01001000 4429f2 0f05 4883f8fc');z('source.loop')
  h('4885c0');j('0f88',bad);z('source.done')
  h('4901c6 4981fe00001000');j('0f87',bad);j('e9','source.loop')
  L('source.done');digest()
 # init(ctx,32,1,fd,0)
 h('4889e7 be20000000 ba01000000 4489e1 4531c0');call('init');check()
 if role=='client':
  header(1);span('send',32,16);io_chunks('send');shutdown()
  span('recv',32,24);valid_header(2);h('4c39742428');nz(bad)
  h('488b442430 4839442438');nz(bad);eof()
  h('488d7c2420 be18000000');j('e8','write');check()
 else:
  span('recv',32,16);valid_header(1)
  h('4c8b742428 4981fe00001000');j('0f87',bad)
  io_chunks('recv');eof();digest()
  h('4c89ef 4c89f6');j('e8','write');check()
  header(2);h('488b442438 4889442430');span('send',32,24);shutdown()
 h('31ff');j('e9','exit')
 L('boot.fail');h('bf02000000');j('e9','exit')
 L(bad);h('bf01000000')
 L('exit');h('b83c000000 0f05 0f0b')
 # parsefd: decimal 1..10 characters, signed positive bound.
 L('parsefd');h('31c0 31c9')
 L('parse.loop');h('0fb617 85d2');z('parse.end')
 h('ffc1 83f90a');j('0f87','parse.bad')
 h('83ea30 83fa09');j('0f87','parse.bad')
 h('486bc00a 4801d0 483dffffff7f');j('0f87','parse.bad')
 h('48ffc7');j('e9','parse.loop')
 L('parse.end');h('85c9');z('parse.bad');h('c3')
 L('parse.bad');h('b8ffffffff c3')
 # FNV-1a literal reused digest algorithm; length <= 1 MiB.
 L('digest');h('48b825232284e49cf2cb 49b8b301000000010000 85f6');z('digest.end')
 L('digest.loop');h('0fb60f 4831c8 490fafc0 48ffc7 ffce');nz('digest.loop')
 L('digest.end');h('c3')
 # Local exact write to stdout: not part of hard deadline; EINTR retry.
 L('write');h('4889f2 4889fe 4885d2');z('write.ok')
 L('write.loop');h('b801000000 bf01000000 0f05 4883f8fc');z('write.loop')
 h('4885c0');j('0f8e','write.bad');h('4801c6 4829c2');nz('write.loop')
 L('write.ok');h('31c0 c3')
 L('write.bad');h('b8ffffffff c3')
 off=len(a.b);a.b.extend(boot);a.labels.update({k:off+v for k,v in bl.items()})
 code=a.finish();size=176+len(code)
 elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x400000+176,64,0,0,64,56,2,0,0,0)
 return elf+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT;out.mkdir(exist_ok=True,parents=True)
 for role in ('client','server'):
  raw=build(role);p=out/role;p.write_bytes(raw);p.chmod(0o755);(out/(role+'.hex')).write_text(raw.hex(' ')+'\n');print(role,len(raw),hashlib.sha256(raw).hexdigest())
