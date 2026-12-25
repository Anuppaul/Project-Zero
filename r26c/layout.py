"""Literal x86-64 machine code and explicit relative fixups only."""
import sys,struct,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r26b'))
from services import entries as services
from fixtures import base_entries,pack,wire,linked
from byte_layout import Image
def build():
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);neg=lambda s:j('0f88',s);ja=lambda s:j('0f87',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+struct.pack('<I',n).hex()+' 0f05')
 def service(idx):h('e8');rs.append((0,len(a.b),idx,0,1,0));h('00000000')
 def stage(name,base):
  h('4885c0');neg(name+'.fail');go(name+'.ok')
  L(name+'.fail');h('f7d8 83f864');z('infra');h('83c0'+f'{base:02x}'+' 89c7');go('exit');L(name+'.ok')
 # argc=7: absolute trusted get, exchange, commit, package, source, destination.
 h('fc 4989e7 49833f07');nz('bad')
 for i in range(2,8):
  h('498b47'+f'{i*8:02x}'+' 80382f');nz('bad')
 # r12 frame, input +0x20, child argv +0x80, stream +0x100, receipt +0x300, verify +0x500, txn +0x1000.
 h('4881ec00200000 4989e4')
 # Require conventional open stdio so private memfds cannot alias descriptors 0..2.
 for fd in range(3):
  h('bf'+struct.pack('<I',fd).hex()+' be01000000 31d2');sc(72);h('4885c0');neg('infra')
 h('31db')
 L('header');h('ba21000000 4829da');z('bad');h('31ff 498d741c20');service(1);h('4885c0');neg('infra');z('header.done');h('4801c3');go('header')
 L('header.done');h('4883fb20');nz('bad');h('41817c2420505a4d49');nz('bad');h('41817c242452523031');nz('bad')
 # src gen (latest sentinel or 1..256), dst gen 1..256 and nonzero id.
 h('498b442428 4883f8ff');z('source.gen');h('4885c0');z('bad');h('483d00010000');ja('bad')
 L('source.gen');h('498b442430 4885c0');z('bad');h('483d00010000');ja('bad');h('49837c243800');z('bad')
 # Existing distinct directory identities: stat follows aliases; stable paths are caller precondition.
 h('498b7f30 498db42400060000');sc(4);h('4885c0');neg('source.invalid')
 h('498b7f38 498db42400070000');sc(4);h('4885c0');neg('dest.invalid')
 h('498b842400060000 493b842400070000');nz('distinct')
 h('498b842408060000 493b842408070000');z('bad')
 L('distinct')
 # Source get binary 16-byte request in +0x70.
 h('498b442428 4989442470 498b442438 4989442478')
 def argv(tool,arg):
  h('498b47'+f'{tool*8:02x}'+' 4989842480000000 498b47'+f'{arg*8:02x}'+' 4989842488000000 49c784249000000000000000')
 def run(inp,n,out,cap):
  h('498dbc2480000000 498db424'+struct.pack('<I',inp).hex()+' ba'+struct.pack('<I',n).hex()+' 498d8c24'+struct.pack('<I',out).hex()+' 41b8'+struct.pack('<I',cap).hex());call('run')
 argv(2,6);run(0x70,16,0x108,241);stage('source',10);h('483df0000000');ja('source.malformed');h('4989442460 4989842400010000')
 # Exchange takes u64 length and exact source bytes. Output has 16-byte receipt header.
 argv(3,5);h('498dbc2480000000 498db42400010000 498b542460 4883c208 498d8c2400030000 41b801010000');call('run');stage('net',20)
 h('498b542460 4883c210 4839d0');nz('net.malformed');h('498b842400030000 493b442460');nz('net.malformed')
 # Compare exact payload and recompute independent FNV-1a receipt.
 h('498db42408010000 498dbc2410030000 498b4c2460 f3a6');nz('net.malformed')
 h('48b825232284e49cf2cb 49b8b301000000010000 498db42408010000 498b4c2460 4885c9');z('fnv.done')
 L('fnv');h('0fb616 4831d0 490fafc0 48ffc6 48ffc9');nz('fnv')
 L('fnv.done');h('493b842408030000');nz('net.malformed')
 # Destination transaction record: 4096 zero bytes; native CRC32C over 4092 bytes.
 h('498dbc2400100000 31c0 b900020000 f348ab 498b442430 4989842400100000 41c784240810000001000000 41c784240c100000505a5431 498b442438 4989842410100000 498b442460 4189842418100000 498db42408010000 498dbc2420100000 4889c1 f3a4')
 h('b8ffffffff 498db42400100000 b9fc0f0000')
 L('crc');h('f20f38f006 48ffc6 ffc9');nz('crc');h('f7d0 41898424fc1f0000')
 argv(4,7);run(0x1000,4096,0x500,1);stage('commit',30);h('4885c0');nz('commit.malformed')
 # Read back exactly the committed generation, not latest.
 h('498b442430 4989442470');argv(2,7);run(0x70,16,0x500,241);stage('verify',40);h('493b442460');nz('verify.malformed')
 h('498db42408010000 498dbc2400050000 498b4c2460 f3a6');nz('verify.malformed')
 h('bf01000000 498db42400030000 498b542460 4883c210 4889d3');service(2);h('4839d8');nz('report.fail');h('31ff');go('exit')
 for name,n in [('bad',1),('source.invalid',11),('dest.invalid',31),('source.malformed',19),('net.malformed',29),('commit.malformed',39),('verify.malformed',49),('report.fail',50),('infra',60)]:
  L(name);h('bf'+struct.pack('<I',n).hex());go('exit')
 L('exit');sc(60);h('0f0b')
 # run(argv,input,n,output,cap) -> output length, negative child exit, -9 abnormal, -100 infrastructure.
 # Local stack: argv/input/n/output/cap/inputfd/outputfd/wait_status/pid.
 L('run');h('53 4883ec50 48893c24 4889742408 4889542410 48894c2418 4c89442420 48c7442428ffffffff 48c7442430ffffffff')
 j('488d3d','memname');h('be01000000');sc(319);h('4885c0');neg('run.error');h('4889442428')
 j('488d3d','memname');h('be01000000');sc(319);h('4885c0');neg('run.error');h('4889442430')
 h('8b7c2428 488b742408 488b542410');service(2);h('483b442410');nz('run.error')
 h('8b7c2428 31f6 31d2');sc(8);h('4885c0');neg('run.error')
 sc(57);h('4885c0');neg('run.error');z('child');h('4889442440')
 L('wait');h('8b7c2440 488d742438 31d2 4531d2');sc(61);h('4883f8fc');z('wait');h('483b442440');nz('run.error')
 h('8b442438 85c0');z('run.output');h('a97f000000');nz('run.abnormal');h('c1e808 83e0ff 83f801');j('0f82','run.abnormal');h('83f806');ja('run.abnormal');h('f7d8 4863d8');go('run.close')
 L('run.abnormal');h('48c7c3f7ffffff');go('run.close')
 L('run.output');h('8b7c2430 488b742418 488b542420 31c9');service(3);h('4885c0');neg('run.error');h('4889c3');go('run.close')
 L('run.error');h('48c7c39cffffff')
 L('run.close');h('8b7c2428 85ff');neg('run.close2');sc(3)
 L('run.close2');h('8b7c2430 85ff');neg('run.return');sc(3)
 L('run.return');h('4889d8 4883c450 5b c3')
 # Child dup memfd, close all extra descriptors, execute exact operator-selected absolute path with empty environment.
 L('child');h('8b7c2428 31f6');sc(33);h('4885c0');neg('child.error')
 h('8b7c2430 be01000000');sc(33);h('4885c0');neg('child.error')
 h('bf03000000 beffffffff 31d2');sc(436);h('4885c0');neg('child.error')
 h('488b3424 488b3e 31d2');sc(59)
 L('child.error');h('bf7f000000');sc(60);h('0f0b')
 L('memname');a.b.extend(b'pz-mirror\0')
 code=a.finish();es=base_entries()+services();tab={i:(v,b,align,k) for i,v,b,align,k in es}
 cs=[(0,0,code,len(code),16,0)]
 for i in (100,101,102):
  v,b,align,k=tab[i];cs.append((i,v,b,len(b),align,k))
 return wire(pack(es),cs,rs),linked(cs,rs)
if __name__=='__main__':
 req,elf=build();(R/'fixtures/mirror.pzs').write_bytes(req);p=R/'fixtures/mirror.elf';p.write_bytes(elf);p.chmod(0o755);print(len(elf))
