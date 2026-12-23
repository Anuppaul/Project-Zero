"""Two direct-byte ELF consumers, each embeds identical SDK bytes."""
import pathlib,struct,sys,hashlib
from layout import component, Image
ROOT=pathlib.Path(__file__).resolve().parent
def fixture(mode):
 sdk,labels=component();a=Image();h,L,j=a.h,a.label,a.rel
 # fd is passed as a single decimal digit, 3..9.
 h('48833c2402');j('0f85','fail');h('488b442410 0fb638 80780100');j('0f85','fail')
 h('83ef30 83ff03');j('0f8c','fail');h('83ff09');j('0f8f','fail')
 h('4189fc 4883ec30 4889e7 be20000000 ba01000000 4489e1 4531c0');j('e8','sdk.init')
 def check():h('85c0');j('0f85','fail')
 check()
 def transfer(name,msg):
  if name=='send':h('c7442420'+msg.hex())
  h('4889e7 488d742420 ba04000000');j('e8','sdk.'+name);check()
  if name=='recv':h('817c2420'+msg.hex());j('0f85','fail')
 def shutdown():h('b830000000 4489e7 be01000000 0f05');check()
 def eof():h('4889e7');j('e8','sdk.eof');check()
 if mode=='writer':transfer('send',b'PZ22');shutdown();transfer('recv',b'ACK!');eof()
 else:transfer('recv',b'PZ22');eof();transfer('send',b'ACK!');shutdown()
 h('31ff');j('e9','exit')
 L('fail');h('bf01000000')
 L('exit');h('b83c000000 0f05 0f0b')
 offset=len(a.b);a.b.extend(sdk)
 a.labels.update({k:offset+v for k,v in labels.items()})
 code=a.finish();size=176+len(code)
 elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x400000+176,64,0,0,64,56,2,0,0,0)
 return elf+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
 out.mkdir(exist_ok=True,parents=True)
 for name in ('writer','reader'):
  raw=fixture(name);p=out/name;p.write_bytes(raw);p.chmod(0o755);(out/(name+'.hex')).write_text(raw.hex(' ')+'\n');print(name,len(raw),hashlib.sha256(raw).hexdigest())
