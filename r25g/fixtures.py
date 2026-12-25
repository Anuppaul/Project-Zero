"""StreamDigest literal authored bytes, independent layout/patch records and native fixture evidence."""
import sys,hashlib,struct,subprocess as sp,importlib.util,tempfile
from pathlib import Path
from core_layout import R
from byte_layout import Image
def mod(name,path):
 spec=importlib.util.spec_from_file_location(name,R.parent/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
lr=mod('core_linkref','r25b/reference.py');pr=mod('core_patchref','r25d/reference.py');ir=mod('core_inspectref','r25c/reference.py')
sys.path.insert(0,str(R.parent/'r25e'))
from catalog import CAT
sys.path.pop(0)
def digest(b):return hashlib.sha256(b).digest()
def comps(version):
 a=Image();h,L,j=a.h,a.label,a.rel
 rel=[]
 def reloc(op,idx,off,kind=1):
  h(op);rel.append((0,len(a.b),idx,off,kind,0));h('00000000' if kind==1 else '0000000000000000')
 h('48833c2401');j('0f85','usage')
 reloc('4c8d25',4,0);reloc('4c8d2d',4,65568)
 h('31db')
 L('read');reloc('8b15',3,0);h('4829da');j('0f84','size')
 h('31ff 498d341c 31c0 0f05 4883f8fc');j('0f84','read')
 h('4885c0');j('0f88','io');j('0f84','eof');h('4801c3');j('e9','read')
 L('eof');h('4885db');branch=len(a.b);j('0f84','size')
 h('4c89e7 4889de 4c89ea');reloc('e8',1,0);h('85c0');j('0f85','io')
 h('4c89ef');reloc('e8',2,0);h('85c0');j('0f85','io')
 h('31ff');j('e9','exit')
 for name,n in [('usage',1),('size',2),('io',3)]:
  L(name);h('bf'+struct.pack('<I',n).hex());j('e9','exit')
 L('exit');h('b83c000000 0f05')
 code=bytearray(a.finish())
 if version==2:
  # Real defect repair: the v1 branch incorrectly rejected empty stdin.
  # v2 branches to the next instruction, allowing SHA256(empty).
  assert code[branch:branch+2]==b'\x0f\x84';code[branch+2:branch+6]=bytes(4)
 code=bytes(code);c=[(0,code,len(code),16,0),(1,CAT[1],len(CAT[1]),64,0),(2,CAT[2],len(CAT[2]),16,0),(0,struct.pack('<I',65537),4,4,1),(0,b'',65600,32,2)]
 return c,rel
def bgf(b):return b'PZ-BGF/1 linux-x86_64-elf\n'+str(len(b)).encode()+b'\nh'+b.hex().encode()+b'\n'
def workflow(c,rel,p,t):
 return b'PZFLOW1\0'+struct.pack('<6I',len(c),len(rel),0,0,len(p),len(t))+b''.join(struct.pack('<6I',id,int(id!=0),len(b),m,a,k)+digest(b) for id,b,m,a,k in c)+b''.join(struct.pack('<6I',*r) for r in rel)+b''.join(b for id,b,*_ in c if not id)+p+t
def evidence():
 c1,r1=comps(1);c2,r2=comps(2);assert r1==r2
 l1=lr.wire([x[1:] for x in c1],r1);l2=lr.wire([x[1:] for x in c2],r2)
 a,b=lr.link(l1),lr.link(l2);assert a!=b and len(a)==len(b)
 p=pr.wire(a,pr.delta(a,b),b);q=pr.wire(b,pr.delta(b,a),a)
 assert pr.patch(p)==(0,b) and pr.patch(q)==(0,a)
 return {'streamdigest-v1.pzl':l1,'streamdigest-v2.pzl':l2,'streamdigest-v1.elf':a,'streamdigest-v2.elf':b,'forward.pzp':p,'reverse.pzp':q,'forward.pzf':workflow(c1,r1,p,bgf(b)),'reverse.pzf':workflow(c2,r2,q,bgf(a)),'v2.pzb':bgf(b)}
def generate():
 files=evidence()
 for name in ['forward','reverse']:
  p=sp.run([R/'pz-core','encode'],input=files[name+'.pzf'],capture_output=True,timeout=25);assert p.returncode==0;files[name+'.pzir']=p.stdout
 for name,b in files.items():
  p=R/'fixtures'/name;p.write_bytes(b)
  if name.endswith('.elf'):p.chmod(0o755)
if __name__=='__main__':generate()
