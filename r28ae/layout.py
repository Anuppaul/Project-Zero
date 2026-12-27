"""Literal byte additions to frozen v7; distinct receipt domain and producer pin."""
if not __debug__:raise RuntimeError("Assertions required")
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent
ROOT=R.parent
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path)
 m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
A=load('old_receipt',ROOT/'r28aa/layout.py')
W=A.W
AD=load('old_probe',ROOT/'r28ad/layout.py')
def producer(probe=False):
 old_image,old_request=W.Image,W.request;hits=[]
 class Strict(old_image):
  def label(self,s):
   super().label(s)
   if s=='export.deadline':
    # Terminal zero failure -> permanent sentinel -1; positive partial
    # already holds positive progress. Never clear either on edit/reset.
    self.h('41837f1c02 750b 41c78780080000ffffffff');hits.append('latch')
   if s=='quit':self.quit=True
  def h(self,s):
   if getattr(self,'quit',False):
    assert s=='31ff';self.quit=False;hits.append('quit')
    s='31ff 4183bf8008000000 7405 bf06000000'
   super().h(s)
   if probe and s in AD.PINS:
    super().h(AD.PINS[s]);hits.append(s)
 def request(op,minor,body):
  if op==76 and body[12:]==W.pad(b'Partial CSV; further export disabled.'):
   msg=b'Export failed; close and restart.'
   hits.append('message')
   return old_request(op,len(msg),body[:12]+W.pad(msg))
  return old_request(op,minor,body)
 W.Image=Strict;W.request=request
 try:code,rs=W.caller()
 finally:W.Image=old_image;W.request=old_request
 assert sorted(hits)==sorted(['latch','quit','message']+(list(AD.PINS) if probe else [])),hits
 cat,cs,_=W.parse_base();cs[0]=(0,0,code,len(code),16,0)
 return W.linked(cs,rs),W.wire(cat,cs,rs)
def receipt(producer_bytes,probe=False):
 old=A.template
 magic=b'PZWRCT02' if probe else b'PZWRCP02'
 def template(sel):
  return struct.pack('<8s6I',magic,2,sel,0,0,0,0)+bytes.fromhex(A.sha(producer_bytes))+bytes.fromhex(A.APPS[('summary','profile')[sel]][1])
 apps=A.inputs();apps['producer']=producer_bytes
 A.template=template
 try:
  code,rs=A.caller(apps);ins=A.inspector() if not probe else None
 finally:A.template=old
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha_component=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha_component=(id,v,b,size,al,k)
 assert sha_component is not None
 def linked(code,rs):
  comps=[(0,0,code,len(code),16,0),cs[2],sha_component]
  return W.linked(comps,rs),W.wire(cat,comps,rs)
 return linked(code,rs),linked(*ins) if ins else None
def evidence():
 for name,data in W.evidence().items():assert (ROOT/'r28w/fixtures'/name).read_bytes()==data
 for name,data in A.evidence().items():assert (ROOT/'r28aa/fixtures'/name).read_bytes()==data
 out={}
 def put(name,pair):
  elf,req=pair;out[name+'.elf']=elf;out[name+'.pzs']=req
  out[name+'.hex']=(elf.hex(' ')+'\n').encode()
 for probe in (False,True):
  p=producer(probe);put('strict-v8-probe' if probe else 'strict-v8',p)
  pub,ins=receipt(p[0],probe);put('receipt-v2-probe' if probe else 'receipt-v2',pub)
  if ins:put('inspect-v2',ins)
 return out
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for name,data in evidence().items():
  q=out/name;q.write_bytes(data);q.chmod(0o755 if name.endswith('.elf') else 0o644)
  print(name,len(data),A.sha(data))
if __name__=='__main__':build(Path(sys.argv[1]))
