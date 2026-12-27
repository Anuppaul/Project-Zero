"""Literal native report validator, shared by publisher/resync/inspector."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
s=importlib.util.spec_from_file_location('strict_prior',ROOT/'r28ae/layout.py')
AE=importlib.util.module_from_spec(s);s.loader.exec_module(AE)
A,W=AE.A,AE.W
u=W.u
def semantic(a):
 h,L,j=a.h,a.label,a.rel
 go=lambda x:j('e9',x);z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x)
 ja=lambda x:j('0f87',x);jb=lambda x:j('0f82',x);jae=lambda x:j('0f83',x);neg=lambda x:j('0f88',x)
 call=lambda x:j('e8',x)
 data=[];BASE=0xe40
 def lit(b):
  label='semantic.literal.'+str(len(data));data.append((label,b))
  j('488d3d',label);h('b9'+u(len(b)).hex());call('semantic.match');h('85c0');z('semantic.bad')
 def num(i):
  call('semantic.number');h('85c0');neg('semantic.bad');h('418987'+u(BASE+4*i).hex())
 def load(reg,i):
  h(reg+u(BASE+4*i).hex())
 def cmp_imm(i,n):h('4181bf'+u(BASE+4*i,n).hex())
 # Cursor RSI and exclusive end RDX; row/profile scratch at +e40.
 L('semantic.valid');h('498db780080000 418b9718080000 4801f2 4183bf0c08000000');nz('semantic.profile')
 lit(b'{"rows":');num(0);h('3d300c0000');ja('semantic.bad');h('85c0');nz('semantic.nonempty')
 lit(b',"first":null,"last":null,"min":null,"max":null}\n');go('semantic.eof')
 L('semantic.nonempty')
 for k,key in enumerate((b'first',b'last',b'min',b'max')):
  lit(b',"'+key+b'":[')
  for i in range(3):
   if i:lit(b',')
   num(1+3*k+i)
  lit(b']')
 lit(b'}\n')
 # Feasibility constraints per column. For 1 row all values equal.
 # For 2+ rows, extrema not present at endpoints require distinct interior
 # observations; reject when missing extrema outnumber available interior rows.
 for i in range(3):
  load('418b87',7+i);load('418b8f',10+i);load('458b87',1+i);load('458b8f',4+i)
  h('39c8');ja('semantic.bad')
  h('4139c0');jb('semantic.bad');h('4139c8');ja('semantic.bad')
  h('4139c1');jb('semantic.bad');h('4139c9');ja('semantic.bad')
  cmp_imm(0,1);nz('semantic.multi.'+str(i))
  h('39c8');nz('semantic.bad');go('semantic.col.done.'+str(i))
  L('semantic.multi.'+str(i));h('4531d2')
  h('4139c0');z('semantic.min.present.'+str(i));h('4139c1');z('semantic.min.present.'+str(i));h('41ffc2')
  L('semantic.min.present.'+str(i));h('4139c8');z('semantic.max.present.'+str(i));h('4139c9');z('semantic.max.present.'+str(i));h('41ffc2')
  L('semantic.max.present.'+str(i));load('418b87',0);h('83e802 4439d0');jb('semantic.bad')
  L('semantic.col.done.'+str(i))
 go('semantic.eof')
 L('semantic.profile')
 for i,key in enumerate((b'bytes',b'rows',b'fields',b'empty_fields',b'quoted_fields',b'min_columns',b'max_columns',b'ragged_rows')):
  lit((b'{' if i==0 else b',')+b'"'+key+b'":');num(i)
 lit(b'}\n')
 load('418b87',1);h('3d300c0000');ja('semantic.bad')
 h('6bc815');load('41398f',0);nz('semantic.bad');h('6bc803');load('41398f',2);nz('semantic.bad')
 for i in (3,4,7):cmp_imm(i,0);nz('semantic.bad')
 h('85c0');z('semantic.empty.profile')
 for i in (5,6):cmp_imm(i,3);nz('semantic.bad')
 go('semantic.eof')
 L('semantic.empty.profile')
 for i in (5,6):cmp_imm(i,0);nz('semantic.bad')
 L('semantic.eof');h('4839d6');nz('semantic.bad');h('b801000000 c3')
 L('semantic.bad');h('31c0 c3')
 # Exact bounded literal comparator. RCX > 0, RSI advances only in-bounds.
 L('semantic.match');h('4889d0 4829f0 4839c8');jb('semantic.match.bad')
 h('f3a6');nz('semantic.match.bad');h('b801000000 c3')
 L('semantic.match.bad');h('31c0 c3')
 # Canonical unsigned decimal, 1..6 digits, leading zero only for zero.
 # A following non-digit remains unconsumed for the exact next literal.
 L('semantic.number');h('4839d6');jae('semantic.num.bad')
 h('440fb606 4183e830 4183f809');ja('semantic.num.bad');h('4585c0');nz('semantic.num.nonzero')
 h('48ffc6 31c0 c3')
 L('semantic.num.nonzero');h('31c0 31c9')
 L('semantic.num.loop');h('4839d6');jae('semantic.num.done')
 h('440fb606 4183e830 4183f809');ja('semantic.num.done');h('83f906');jae('semantic.num.bad')
 h('6bc00a 4401c0 48ffc6 ffc1');go('semantic.num.loop')
 L('semantic.num.done');h('c3')
 L('semantic.num.bad');h('b8ffffffff c3')
 for label,b in data:L(label);a.b.extend(b)
def receipt_helpers(a,svc):
 h,L,j=a.h,a.label,a.rel
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);ja=lambda x:j('0f87',x);go=lambda x:j('e9',x)
 # Same exact integrity checks as v2, then native semantic gate.
 L('receipt.valid')
 h('418b8718060000 3d81000000');j('0f82','receipt.bad');h('3d80020000');ja('receipt.bad')
 h('418b8f18080000 85c9');z('receipt.bad');h('81f900020000');ja('receipt.bad')
 h('81c180000000 39c8');nz('receipt.bad')
 h('418b870c080000 83f801');ja('receipt.bad');h('85c0');nz('receipt.valid.profile')
 j('488d35','receipt.summary');go('receipt.compare')
 L('receipt.valid.profile');j('488d35','receipt.profile.template')
 L('receipt.compare');h('498dbf00080000 b918000000 f3a6');nz('receipt.bad')
 h('4883c604 4883c704 b944000000 f3a6');nz('receipt.bad')
 h('498dbf80080000 418bb718080000 498d97000e0000');svc(2);h('85c0');nz('receipt.bad')
 h('498db760080000 498dbf000e0000 b920000000 f3a6');nz('receipt.bad')
 j('e9','semantic.valid') # tail-call, result returned to original caller
 L('receipt.bad');h('31c0 c3')
 L('receipt.summary');a.b.extend(A.template(0))
 L('receipt.profile.template');a.b.extend(A.template(1))
 semantic(a)
def fake(raw):
 # Test-only native zero-status consumer. One kernel write, compare exact
 # length; no user-controlled bytes, no decoder, no external executable.
 a=W.Image();h,L,j=a.h,a.label,a.rel
 h('bf01000000');j('488d35','raw');h('ba'+u(len(raw)).hex()+' b801000000 0f05 483d'+u(len(raw)).hex());j('0f85','bad')
 h('31ff');j('e9','exit');L('bad');h('bf03000000');L('exit');h('b83c000000 0f05 0f0b');L('raw');a.b.extend(raw)
 b=a.finish();cs=[(0,0,b,len(b),16,0)];return W.linked(cs,[])
def evidence():
 for n,b in AE.evidence().items():assert (ROOT/'r28ae/fixtures'/n).read_bytes()==b,n
 apps=A.inputs();apps['producer']=(ROOT/'r28ae/fixtures/strict-v8.elf').read_bytes()
 old_template,old_helper=A.template,A.receipt_helpers
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha_component=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha_component=(id,v,b,size,al,k)
 assert sha_component is not None
 out={}
 def put(name,code,rs):
  comps=[(0,0,code,len(code),16,0),cs[2],sha_component];elf=W.linked(comps,rs)
  out[name+'.elf']=elf;out[name+'.pzs']=W.wire(cat,comps,rs);out[name+'.hex']=(elf.hex(' ')+'\n').encode()
 try:
  A.receipt_helpers=receipt_helpers
  for probe in (False,True):
   if probe:
    apps['summary']=fake(b'{"rows":1,"first":[0,0,0],"last":[1,0,0],"min":[0,0,0],"max":[1,0,0]}\n')
    apps['profile']=fake(b'{"bytes":20,"rows":1,"fields":3,"empty_fields":0,"quoted_fields":0,"min_columns":3,"max_columns":3,"ragged_rows":0}\n')
   def template(sel):
    return struct.pack('<8s6I',b'PZWRCT03' if probe else b'PZWRCP03',3,sel,0,0,0,0)+bytes.fromhex(A.sha(apps['producer']))+bytes.fromhex(A.sha(apps[('summary','profile')[sel]]))
   A.template=template
   put('receipt-v3-probe' if probe else 'receipt-v3',*A.caller(apps))
   if not probe:put('inspect-v3',*A.inspector())
 finally:A.template=old_template;A.receipt_helpers=old_helper
 return out
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
