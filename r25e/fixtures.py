"""External explicit request evidence; no production orchestration."""
import struct,sys,subprocess as sp
from pathlib import Path
from catalog import R,CAT,digest
from byte_layout import Image
import importlib.util
spec=importlib.util.spec_from_file_location('linkref',R.parent/'r25b/reference.py');lm=importlib.util.module_from_spec(spec);spec.loader.exec_module(lm)
linkwire,link=lm.wire,lm.link
# r25d reference module name collides; load explicitly for evidence.
import importlib.util
spec=importlib.util.spec_from_file_location('patchref',R.parent/'r25d/reference.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def layout(data):
 a=Image();h,L,j=a.h,a.label,a.rel
 # sha(data,len,digest); writer(digest); both explicit relocations.
 h('48bf0000000000000000 be'+len(data).to_bytes(4,'little').hex()+' 48bb0000000000000000 4889da e800000000 85c0');j('0f85','bad')
 h('4889df e800000000 85c0');j('0f85','bad');h('31ff');j('e9','exit');L('bad');h('bf01000000');L('exit');h('b83c000000 0f05')
 c=[(0,a.finish(),len(a.finish()),16,0),(1,CAT[1],len(CAT[1]),64,0),(2,CAT[2],len(CAT[2]),16,0),(0,data,len(data),1,1),(0,b'',32,32,2)]
 rel=[(0,2,3,0,2,0),(0,17,4,0,2,0),(0,29,1,0,1,0),(0,45,2,0,1,0)]
 return c,rel
def native_link(c,rel):
 req=linkwire([x[1:] for x in c],rel,(0,0))
 result=sp.run([R.parent/'r25b/pz-link2'],input=req,capture_output=True,timeout=10);assert result.returncode==0 and result.stdout==link(req)
 return result.stdout
def flow(c,rel,patch,transport):
 return b'PZFLOW1\0'+struct.pack('<6I',len(c),len(rel),0,0,len(patch),len(transport))+b''.join(struct.pack('<6I',id,int(id!=0),len(b),m,a,k)+digest(b) for id,b,m,a,k in c)+b''.join(struct.pack('<6I',*r) for r in rel)+b''.join(b for id,b,*_ in c if not id)+patch+transport
def bgf(b):return b'PZ-BGF/1 linux-x86_64-elf\n'+str(len(b)).encode()+b'\nh'+b.hex().encode()+b'\n'
def evidence(data,new):
 c,rel=layout(data);d,rel2=layout(new);assert rel==rel2
 a,b=native_link(c,rel),native_link(d,rel)
 req=p.wire(a,p.delta(a,b),b)
 return flow(c,rel,req,bgf(b)),a,b
if __name__=='__main__':
 a,b=b'component catalog version 1',b'component catalog version 2'
 req,old,new=evidence(a,b)
 for name,blob in [('workflow.pzf',req),('original.elf',old),('updated.elf',new)]:
  f=R/'fixtures'/name;f.write_bytes(blob)
  if name.endswith('.elf'):f.chmod(0o755)
 print(len(req),len(old),len(new))

def boundary(n=1044480):
 # 32 components, 256 relocations, deliberately faulting entry (never executed by flow).
 code=b'\x0f\x0b'+bytes(2048)
 c=[(0,code,len(code),1,0)]+[(2,CAT[2],len(CAT[2]),1,0)]*30+[(0,b'a'*n,n,1,1)]
 rel=[(0,2+i*8,31,i%n,2,0) for i in range(256)]
 old=native_link(c,rel)
 d=c[:-1]+[(0,b'b'+b'a'*(n-1),n,1,1)]
 new=native_link(d,rel)
 return flow(c,rel,p.wire(old,p.delta(old,new),new),bgf(new)),new
