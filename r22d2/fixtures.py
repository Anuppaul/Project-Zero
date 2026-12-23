"""Literal standalone consumers: auxv resolver, anonymous RW copy, RX seal."""
import pathlib,struct,sys,hashlib
from resolver import Image,resolver,d1
ROOT=pathlib.Path(__file__).resolve().parent
def bootstrap(a,sdk,labels):
 h,L,j=a.h,a.label,a.rel
 L('boot');h('4154 4155 4156 4189f6 4531e4 83fe02');j('0f87','boot.bad');j('0f84','boot.map')
 j('e8','aux');h('4989c4 4183fe01');j('0f85','boot.map');h('4d85e4');j('0f84','boot.bad')
 L('boot.map')
 h('b809000000 31ff be00100000 ba03000000 41ba22000000 49c7c0ffffffff 4531c9 0f05 4885c0');j('0f88','boot.bad')
 h('4989c5 4889c7');j('488d35','sdk.embedded')
 h('b9'+struct.pack('<I',len(sdk)).hex()+' fc f3a4')
 h('4d89a5'+struct.pack('<I',labels['clock.slot']).hex())
 h('b80a000000 4c89ef be00100000 ba05000000 0f05 4885c0');j('0f85','boot.unmap')
 h('4c89e8');j('e9','boot.ret')
 L('boot.unmap');h('b80b000000 4c89ef be00100000 0f05')
 L('boot.bad');h('31c0')
 L('boot.ret');h('415e 415d 415c c3')
def bootstrap_image():
 sdk,labels=d1.component();a=Image();bootstrap(a,sdk,labels);resolver(a);a.label('sdk.embedded');a.b.extend(sdk)
 return a.finish(),{k:a.labels[k] for k in ('boot','aux','resolve','sdk.embedded')}
def fixture(mode):
 sdk,labels=d1.component();a=Image();h,L,j=a.h,a.label,a.rel
 assert len(sdk)<=4096 and sdk[labels['clock.slot']:labels['clock.slot']+8]==bytes(8)
 # fd 3..9; optional 'b' require-bound, 'f' force fallback.
 h('31f6 48833c2402');j('0f84','args.fd')
 h('48833c2403');j('0f85','fail')
 h('488b442418 80780100');j('0f85','fail')
 h('803862');j('0f84','args.bound')
 h('803866');j('0f85','fail');h('be02000000');j('e9','args.fd')
 L('args.bound');h('be01000000')
 L('args.fd');h('488b442410 0fb638 80780100');j('0f85','fail')
 h('83ef30 83ff03');j('0f8c','fail');h('83ff09');j('0f8f','fail')
 h('4189fc 4889e7');j('e8','boot');h('4885c0');j('0f84','boot.fail');h('4889c5')
 h('4883ec30 4889e7 be20000000 ba01000000 4489e1 4531c0')
 def call(name):
  h('488d85'+struct.pack('<I',labels['sdk.'+name]).hex()+' ffd0')
 def check():h('85c0');j('0f85','fail')
 call('init');check()
 def transfer(name,msg):
  if name=='send':h('c7442420'+msg.hex())
  h('4889e7 488d742420 ba04000000');call(name);check()
  if name=='recv':h('817c2420'+msg.hex());j('0f85','fail')
 def shutdown():h('b830000000 4489e7 be01000000 0f05');check()
 def eof():h('4889e7');call('eof');check()
 if mode=='writer':transfer('send',b'PZ22');shutdown();transfer('recv',b'ACK!');eof()
 else:transfer('recv',b'PZ22');eof();transfer('send',b'ACK!');shutdown()
 h('31ff');j('e9','exit')
 L('boot.fail');h('bf02000000');j('e9','exit')
 L('fail');h('bf01000000')
 L('exit');h('b83c000000 0f05 0f0b')
 bootstrap(a,sdk,labels);resolver(a);L('sdk.embedded');a.b.extend(sdk)
 code=a.finish();size=176+len(code)
 elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x400000+176,64,0,0,64,56,2,0,0,0)
 return elf+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT;out.mkdir(exist_ok=True,parents=True)
 raw,labels=bootstrap_image();(out/'bootstrap.bin').write_bytes(raw);(out/'bootstrap.hex').write_text(raw.hex(' ')+'\n');(out/'bootstrap.map').write_text(''.join(f'{v:04x} {k}\n' for k,v in labels.items()));print('bootstrap',len(raw),hashlib.sha256(raw).hexdigest())
 for name in ('writer','reader'):
  raw=fixture(name);p=out/name;p.write_bytes(raw);p.chmod(0o755);(out/(name+'.hex')).write_text(raw.hex(' ')+'\n');print(name,len(raw),hashlib.sha256(raw).hexdigest())
