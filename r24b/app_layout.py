"""Literal x86-64 authoring; external packing and relative fixups only."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image,elf,imm
def layout(v2=False):
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);jb=lambda s:j('0f82',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 # stack counters, output at +256, buffer at +4096.
 h('48833c2401');nz('bad');h('4881ec00200000 4989e4 fc 4c89e7 31c0 b908000000 f348ab')
 L('read');h('31ff 498db42400100000 ba00100000');sc(0);h('4883f8fc');z('read');h('4885c0');j('0f88','bad');z('report')
 h('49010424');jb('bad');h('4d8dac2400100000 4d8d740500')
 L('byte');h('4d39f5');z('read');h('410fb64500 49ffc5 3c0a');nz('cr' if v2 else 'nul')
 h('498344240801');jb('bad');go('byte')
 if v2:
  L('cr');h('3c0d');nz('nul');h('498344242001');jb('bad');go('byte')
 L('nul');h('84c0');nz('high');h('498344241001');jb('bad');go('byte')
 L('high');h('3c80');jb('byte');h('498344241801');jb('bad');go('byte')
 L('report');h('498dbc2400010000')
 for name,off in [('bytes',0),('lf',8),('nul',16),('high',24),*([('cr',32)] if v2 else [])]:
  j('488d35','label.'+name);h('b9'+imm(len(name)+1)+' f3a4')
  h('498b8424'+imm(off));call('decimal');h('b00a aa')
 h('498db42400010000 4889fa 4829f2 4989f5 4989d6')
 L('write');h('4d85f6');z('ok');h('bf01000000 4c89ee 4c89f2');sc(1);h('4883f8fc');z('write');h('4885c0');j('0f8e','bad');h('4901c5 4929c6');go('write')
 L('ok');h('31ff');go('exit')
 L('bad');h('bf01000000')
 L('exit');sc(60);h('0f0b')
 L('decimal');h('31c9 bb0a000000')
 L('digit');h('31d2 48f7f3 80c230 52 48ffc1 4885c0');nz('digit')
 L('digits');h('58 aa 48ffc9');nz('digits');h('c3')
 for name in ('bytes','lf','nul','high',*(['cr'] if v2 else [])):L('label.'+name);a.b.extend(name.encode()+b'=')
 return elf(a.finish())
def manifest(b):
 return {'version':'PZ-BGF/1','target':'linux-x86_64-elf','size':len(b),'records':['h'+b[i:i+64].hex() for i in range(0,len(b),64)]}
if __name__=='__main__':
 p=Path(sys.argv[1]);b=layout('--v2' in sys.argv);p.write_text(json.dumps(manifest(b),indent=2)+'\n');print(len(b),hashlib.sha256(b).hexdigest())
