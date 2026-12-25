"""External explicit byte layout only, no instruction selection or compiler."""
import sys,struct,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r26b'))
from fixtures import base_entries,pack,wire,linked
from services import entries as services
from byte_layout import Image
def build(version):
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);go=lambda x:j('e9',x)
 def call(idx):
  h('e8');rs.append((0,len(a.b),idx,0,1,0));h('00000000')
 h('fc 48833c2401');nz('usage')
 # stack scratch 4096 bytes, r12 buffer, r13 total, r14 LF count.
 h('4881ec00100000 4989e4 4531ed 4531f6')
 L('read');h('31ff 4c89e6 ba00100000');call(1);h('4885c0');neg('io');z('report')
 h('4901c5 4981fd00000100');j('0f87','size')
 h('4889c1 4c89e6')
 L('count');h('803e');patch=len(a.b);h('0d' if version==1 else '0a');nz('next');h('49ffc6')
 L('next');h('48ffc6 48ffc9');nz('count');go('read')
 L('report');h('4d892c24 4d89742408 bf01000000 4c89e6 ba10000000');call(2);h('4883f810');nz('io');h('31ff');go('exit')
 for name,n in [('usage',1),('size',2),('io',3)]:L(name);h('bf'+struct.pack('<I',n).hex());go('exit')
 L('exit');h('b83c000000 0f05 0f0b')
 code=a.finish();es=base_entries()+services();t={i:(v,b,al,k) for i,v,b,al,k in es}
 cs=[(0,0,code,len(code),16,0)]
 for i in (100,101):
  v,b,al,k=t[i];cs.append((i,v,b,len(b),al,k))
 return wire(pack(es),cs,rs),linked(cs,rs)
def patch(old,new):
 diffs=[i for i,(x,y) in enumerate(zip(old,new)) if x!=y]
 assert len(old)==len(new) and len(diffs)==1
 i=diffs[0]
 return b'PZPAT01\0'+struct.pack('<4I',len(old),len(new),1,0)+hashlib.sha256(old).digest()+hashlib.sha256(new).digest()+struct.pack('<4I',i,1,1,0)+old+new[i:i+1]
def evidence():
 w1,b1=build(1);w2,b2=build(2)
 return {'v1.pzs':w1,'v2.pzs':w2,'v1.elf':b1,'v2.elf':b2,'forward.pzp':patch(b1,b2),'reverse.pzp':patch(b2,b1)}
if __name__=='__main__':
 for name,b in evidence().items():
  p=R/'fixtures'/name;p.write_bytes(b)
  if name.endswith('.elf'):p.chmod(0o755)
