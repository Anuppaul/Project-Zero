"""Literal ExportQuery caller and independent explicit SDK request evidence."""
import struct,sys,subprocess as sp,importlib.util
from catalog import R,entries,pack,digest
from sdk_layout import blobs
sys.path.insert(0,str(R.parent/'r24a'))
from byte_layout import Image
spec=importlib.util.spec_from_file_location('linkref',R.parent/'r25b/reference.py');lr=importlib.util.module_from_spec(spec);spec.loader.exec_module(lr)
def wire(catalog,cs,rs,entry=(0,0)):
 return b'PZSDK01\0'+struct.pack('<8I',1,len(catalog),len(cs),len(rs),*entry,sum(len(b) for id,v,b,m,a,k in cs if not id),0)+catalog+b''.join(struct.pack('<6I',id,v,len(b),m,a,k)+digest(b) for id,v,b,m,a,k in cs)+b''.join(struct.pack('<6I',*r) for r in rs)+b''.join(b for id,v,b,m,a,k in cs if not id)
def caller(image_id=4,es=None):
 es=entries() if es is None else es
 tab={id:(v,b,a,k) for id,v,b,a,k in es};a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
 def reloc(op,idx,off=0):
  h(op);rs.append((0,len(a.b),idx,off,1,0));h('00000000')
 # argc=1, read exact 8 bytes ID/ABI plus EOF; 9-byte scratch lets us reject trailing data.
 h('48833c2401');j('0f85','usage');h('4883ec18 31db')
 L('read');h('ba09000000 4829da');j('0f84','invalid');h('31ff 488d341c 31c0 0f05 4883f8fc');j('0f84','read');h('4885c0');j('0f88','io');j('0f84','eof');h('4801c3');j('e9','read')
 L('eof');h('4883fb08');j('0f85','invalid')
 # call resolver(base,6335,id,abi)
 reloc('4c8d25',4);h('4c89e7 be'+struct.pack('<I',len(tab[image_id][1])).hex()+' 8b1424 8b4c2404');reloc('e8',2)
 h('4885c0');j('0f84','invalid')
 # returned pointer bounded to 16 bytes within image; compute SHA256 of exact export prefix.
 h('4c39e0');j('0f82','invalid');h('4889c7 4c29e0 48 3d'+struct.pack('<I',len(tab[image_id][1])-16).hex());j('0f87','invalid')
 h('be10000000');reloc('4c8d2d',5);h('4c89ea');reloc('e8',1);h('85c0');j('0f85','io')
 h('4c89ef');reloc('e8',3);h('85c0');j('0f85','io');h('31ff');j('e9','exit')
 for name,n in [('usage',1),('invalid',2),('io',3)]:
  L(name);h('bf'+struct.pack('<I',n).hex());j('e9','exit')
 L('exit');h('b83c000000 0f05')
 code=a.finish();cs=[(0,0,code,len(code),16,0)]
 for id in [1,3,2,image_id]:
  v,b,align,k=tab[id];cs.append((id,v,b,len(b),align,k))
 cs.append((0,0,b'',32,32,2))
 return cs,rs
ADD64=bytes.fromhex('488d0437 c3')
def addcaller(es):
 # Exact 16-byte stdin operands, EOF, native add64 SysV call, 8-byte result.
 t={id:(v,b,a,k) for id,v,b,a,k in es};v,b,align,k=t[77]
 a=Image();h,L,j=a.h,a.label,a.rel
 h('48833c2401');j('0f85','usage');h('4883ec28 31db')
 L('read');h('ba11000000 4829da');j('0f84','bad');h('31ff 488d341c 31c0 0f05 4883f8fc');j('0f84','read');h('4885c0');j('0f88','io');j('0f84','eof');h('4801c3');j('e9','read')
 L('eof');h('4883fb10');j('0f85','bad');h('488b3c24 488b742408 e8');rel=[(0,len(a.b),1,0,1,0)];h('00000000 48890424 4889e6 ba08000000 bf01000000')
 L('write');h('b801000000 0f05 4883f8fc');j('0f84','write');h('4885c0');j('0f8e','io');h('4801c6 4829c2');j('0f85','write');h('31ff');j('e9','exit')
 for name,n in [('usage',1),('bad',2),('io',3)]:
  L(name);h('bf'+struct.pack('<I',n).hex());j('e9','exit')
 L('exit');h('b83c000000 0f05')
 code=a.finish();return [(0,0,code,len(code),16,0),(77,v,b,len(b),align,k)],rel
def linked(cs,rs):return lr.link(lr.wire([x[2:] for x in cs],rs))
def evidence():
 es=entries();cat=pack(es);out={'catalog.pzc':cat}
 for label,id in [('v10',4),('v11',5)]:
  cs,rs=caller(id,es);out[label+'.pzs']=wire(cat,cs,rs);out[label+'.elf']=linked(cs,rs)
 # New independently pinned callable catalog ID, runtime selector unchanged.
 ext=es+[(77,1,ADD64,16,0)]
 ec=pack(ext);cs,rs=addcaller(ext);out['extended.pzc']=ec;out['extended.pzs']=wire(ec,cs,rs);out['extended.elf']=linked(cs,rs)
 return out
if __name__=='__main__':
 for name,b in evidence().items():
  p=R/'fixtures'/name;p.write_bytes(b)
  if name.endswith('.elf'):p.chmod(0o755)
