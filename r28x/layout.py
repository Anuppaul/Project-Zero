"""External placement of literal x86-64 bytes; no assembler or instruction selection."""
import hashlib,importlib.util,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('frozen_layout',ROOT/'r28w/layout.py')
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
Image=W.Image;u=W.u;CAT_PIN=W.CAT_PIN
MAX=3120
def sha(b):return hashlib.sha256(b).hexdigest()
def caller():
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[];fragments=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);ja=lambda x:j('0f87',x);jbe=lambda x:j('0f86',x);jae=lambda x:j('0f83',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def emit(b):
  name='json.'+str(len(fragments));fragments.append((name,b))
  j('488d35',name);h('b9'+u(len(b)).hex()+' f3a4')
 # r15 immutable stack base: row count +0, first +4, last +16, min +28,
 # max +40, 21-byte record +64, sigaction +96, JSON buffer +144.
 h('48833c2401');nz('usage');h('4881ec00030000 4989e7 fc 4c89ff 31c0 b960000000 f348ab')
 # SIGPIPE ignore (native failure exit 3 rather than signal).
 h('49c7476001000000 bf0d000000 498d7760 31d2 41ba08000000 b80d000000 0f05 4885c0');neg('io')
 L('row.start');h('41813f'+u(MAX).hex());z('cap');h('4531f6')
 L('read.more')
 h('31ff 4b8d743740 ba15000000 4c29f2');svc(1)
 h('4885c0');neg('io');z('eof')
 h('4901c6 4983fe15');ja('io');nz('read.more')
 for i in range(3):
  off=0x40+7*i;h('498d77'+f'{off:02x}'+' 31c0 b906000000')
  L('digit.'+str(i));h('0fb616 83ea30 83fa09');ja('syntax')
  h('6bc00a 01d0 48ffc6 ffc9');nz('digit.'+str(i))
  h('803e'+('0a' if i==2 else '2c'));nz('syntax')
  first,last,low,high=[x+4*i for x in (4,16,28,40)]
  h('418947'+f'{last:02x}'+' 41833f00');nz('compare.'+str(i))
  for o in (first,low,high):h('418947'+f'{o:02x}')
  go('next.'+str(i))
  L('compare.'+str(i));h('413b47'+f'{low:02x}');jae('max.'+str(i))
  h('418947'+f'{low:02x}')
  L('max.'+str(i));h('413b47'+f'{high:02x}');jbe('next.'+str(i))
  h('418947'+f'{high:02x}')
  L('next.'+str(i))
 h('41ff07');go('row.start')
 L('cap');h('31ff 498d7740 ba01000000');svc(1);h('4885c0');neg('io');nz('large');go('render')
 L('eof');h('4d85f6');nz('syntax')
 L('render');h('498dbf90000000 41833f00');nz('render.rows')
 emit(b'{"rows":0,"first":null,"last":null,"min":null,"max":null}\n');go('output')
 L('render.rows');emit(b'{"rows":');h('418b07');call('decimal')
 for label,offset in [(b'first',4),(b'last',16),(b'min',28),(b'max',40)]:
  emit(b',"'+label+b'":[')
  for i in range(3):
   if i:emit(b',')
   h('418b47'+f'{offset+i*4:02x}');call('decimal')
  emit(b']')
 emit(b'}\n')
 L('output');h('4889fa 498db790000000 4829f2 4989d6 bf01000000');svc(2);h('4c39f0');nz('io')
 h('31ff');go('exit')
 for name,code in [('usage',1),('large',2),('io',3),('syntax',6)]:
  L(name);h('bf'+u(code).hex());go('exit')
 L('exit');h('b83c000000 0f05 0f0b')
 # RAX unsigned -> canonical decimal, RDI advanced (same algorithm as R24-E).
 L('decimal');h('4883ec20 488d742420 b90a000000')
 L('decimal.digit');h('31d2 48f7f1 80c230 48ffce 8816 4885c0');nz('decimal.digit')
 h('488d4c2420 4829f1 f3a4 4883c420 c3')
 for name,b in fragments:L(name);a.b.extend(b)
 return a.finish(),rs
def evidence():
 cat,cs,_=W.parse_base();code,rs=caller();cs[0]=(0,0,code,len(code),16,0)
 elf=W.linked(cs,rs);return {'inventory-summary.pzs':W.wire(cat,cs,rs),'inventory-summary.elf':elf,'inventory-summary.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  p=out/n;p.write_bytes(b);p.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),sha(b))
if __name__=='__main__':build(pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'fixtures')
