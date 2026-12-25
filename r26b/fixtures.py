"""Literal native application/probe caller and explicit SDK catalog records."""
import importlib.util,sys,struct,subprocess as sp
from pathlib import Path
from services import R,entries as services,NAMES
# Preserve exact R26-A catalog and wire implementation, loaded externally.
sys.path.insert(0,str(R.parent/'r26a'))
from catalog import entries as base_entries,pack,digest
spec=importlib.util.spec_from_file_location("r26a_fixture_helpers",R.parent/"r26a/fixtures.py");prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
wire,linked=prior.wire,prior.linked
sys.path.pop(0)
from byte_layout import Image
def build_caller(kind):
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);neg=lambda s:j('0f88',s);ja=lambda s:j('0f87',s);jb=lambda s:j('0f82',s);go=lambda s:j('e9',s);ov=lambda s:j('0f80',s)
 def reloc(op,idx,off=0):
  h(op);rs.append((0,len(a.b),idx,off,1,0));h('00000000')
 def call(id):reloc('e8',id-99)
 def sc(n):h('b8'+struct.pack('<I',n).hex()+' 0f05')
 def exit_labels(names):
  for name,n in names:
   L(name);h('bf'+struct.pack('<I',n).hex());go('exit')
  L('exit');sc(60);h('0f0b')
 h('fc 48833c2401');nz('usage')
 if kind=='relay':
  # 48-byte exact binary request to stdin; 49-byte scratch to detect trailing bytes.
  h('4883ec40 4989e4');reloc('4c8d2d',7);h('4531f6')
  L('header');h('ba31000000 4c29f2');z('bad');h('31ff 4b8d3434');call(100);h('4885c0');neg('io');z('header.done');h('4901c6');go('header')
  L('header.done');h('4983fe30');nz('bad')
  h('41813c24505a494f');nz('bad');h('41817c240452455131');nz('bad')
  h('41837c240801');z('mode.ok');h('41837c240802');nz('bad')
  L('mode.ok');h('41837c240c03');j('0f8c','bad');h('41837c241003');j('0f8c','bad')
  h('418b44240c 413b442410');z('bad')
  h('418b442414 85c0');z('bad');h('3d00000100');ja('bad');h('41817c241860ea0000');ja('bad');h('41837c241c00');nz('bad')
  h('41837c240801');nz('range.check');h('49837c242000');nz('bad');h('49837c242800');nz('bad');go('deadline')
  L('range.check')
  for off in (0x20,0x28):
   h('498b4424'+f'{off:02x}'+' 4885c0');neg('bad');h('418b542414 4801d0');ov('bad')
  L('deadline');call(104);h('4885c0');neg('io');h('418b542418 4869d240420f00 4801c2');ov('bad')
  h('418b7c240c be01000000');call(105);h('4885c0');neg('io');z('timeout')
  h('418b7c240c 4c89ee 418b542414 41837c240801');nz('pread');call(100);go('read.done')
  L('pread');h('498b4c2420');call(102)
  L('read.done');h('4885c0');neg('io');h('4889c3');z('report')
  h('41837c240801');nz('pwrite.start');h('418b7c2410 4c89ee 4889da');call(101);h('4839d8');nz('io');go('report')
  L('pwrite.start');h('4531ff')
  L('pwrite');h('418b7c2410 4b8d743d00 4889da 4c29fa 498b4c2428 4c01f9');call(103);h('4885c0');j('0f8e','io');h('4901c7 4939df');nz('pwrite')
  L('report');h('49895c2438 bf01000000 498d742438 ba08000000');call(101);h('4883f808');nz('io');h('31ff');go('exit')
  exit_labels([('usage',1),('bad',2),('io',3),('timeout',4)])
 else:
  # Probe: 32-byte header, 16-byte result (i64 return, u64 signal count), optional read bytes.
  h('4883ec60 4989e4');reloc('4c8d2d',7);h('4531f6')
  # install SIGUSR1 without SA_RESTART; kernel struct sigaction 32 B, raw restorer.
  j('488d05','handler');h('4989442440 49c744244800000004');j('488d05','restorer');h('4989442450 49c744245800000000')
  h('bf0a000000 498d742440 31d2 41ba08000000');sc(13);h('4885c0');neg('io')
  L('header');h('ba21000000 4c29f2');z('bad');h('31ff 4b8d3434');call(100);h('4885c0');neg('io');z('header.done');h('4901c6');go('header')
  L('header.done');h('4983fe20');nz('bad');h('41837c241c00');nz('bad')
  # readiness marker to stderr after signal installation/header parse for EINTR tests
  h('41c644243852 bf02000000 498d742438 ba01000000');call(101);h('4883f801');nz('io')
  # deterministic write buffer; actual service checks requested length
  h('4c89ef b900000100 b0a5 f3aa')
  for id in range(100,106):
   h('41833c24'+f'{id:02x}');z('op'+str(id))
  go('bad')
  for id in range(100,106):
   L('op'+str(id))
   if id==105:h('418b7c2404 418b742418 498b542410')
   elif id!=104:h('418b7c2404 4c89ee 498b542408 498b4c2410')
   call(id);go('result')
  L('result');h('4989c7 4989442428 498b8500000100 4989442430 bf01000000 498d742428 ba10000000');call(101);h('4883f810');nz('io')
  h('4d85ff');j('0f8e','ok');h('41833c2464');z('data');h('41833c2466');nz('ok')
  L('data');h('bf01000000 4c89ee 4c89fa');call(101);h('4c39f8');nz('io')
  L('ok');h('31ff');go('exit')
  exit_labels([('usage',1),('bad',2),('io',3)])
  L('handler');reloc('48ff05',7,65536);h('c3')
  L('restorer');sc(15);h('0f0b')
 code=a.finish()
 cs=[(0,0,code,len(code),16,0)]+[(i,v,b,len(b),align,k) for i,v,b,align,k in services()]+[(0,0,b'',65544,16,2)]
 return cs,rs
def evidence():
 es=base_entries()+services();cat=pack(es);out={'services.pzc':cat}
 for kind in ('relay','probe'):
  c,rs=build_caller(kind);out[kind+'.pzs']=wire(cat,c,rs);out[kind+'.elf']=linked(c,rs)
 return out
if __name__=='__main__':
 for name,b in evidence().items():
  p=R/'fixtures'/name;p.write_bytes(b)
  if name.endswith('.elf'):p.chmod(0o755)
