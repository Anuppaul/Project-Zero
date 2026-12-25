"""Reviewed literal byte fixtures; no compiler/assembler."""
import sys,hashlib,json,tarfile
from pathlib import Path
from reference import wire
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r24a'))
from byte_layout import Image
def comp(b,k=0,align=1,mem=None):return (b,len(b) if mem is None else mem,align,k)
def requests():
 # LEA to BSS (REL32), check zero, write/read, load pointer from RW (REL32).
 a=Image();h,L,j=a.h,a.label,a.rel
 h('488d1d00000000 48833b00');j('0f85','fail');h('48c70307000000 48833b07');j('0f85','fail')
 ptr=len(a.b)+3;h('488b3500000000 b801000000 bf01000000 ba04000000 0f05 83f804');j('0f85','fail')
 h('31ff b83c000000 0f05');L('fail');h('bf01000000 b83c000000 0f05')
 cs=[comp(a.finish(),align=16),comp(b'BSS\n',1,16),comp(bytes(8),2,8),comp(b'',2,4096,4096)]
 yield 'all-segments',wire(cs,[(0,3,3,0,1,0),(0,ptr,2,0,1,0),(2,0,1,0,2,0)]),0,b'BSS\n'
 # Pure BSS RW (p_filesz=0), no R. Touch first and last bytes of 4096.
 a=Image();h,L,j=a.h,a.label,a.rel
 h('48bb0000000000000000 803b00');j('0f85','fail');h('80bbff0f000000');j('0f85','fail')
 h('c60301 c683ff0f000002 803b01');j('0f85','fail');h('80bbff0f000002');j('0f85','fail')
 h('31ff b83c000000 0f05');L('fail');h('bf01000000 b83c000000 0f05')
 yield 'pure-bss',wire([comp(a.finish()),comp(b'',2,4096,4096)],[(0,2,1,0,2,0)]),0,b''
 # Actual Linux memory-permission negatives (SIGSEGV).
 for name,k in [('write-rx',0),('write-r',1),('exec-rw',2)]:
  code=bytes.fromhex('48b80000000000000000 '+('ffd0' if k==2 else 'c60090')+' 31ff b83c000000 0f05')
  cs=[comp(code),comp(b'\xc3',k)]
  yield name,wire(cs,[(0,2,1,0,2,0)]),-11,b''
 # Partially file-backed RW with BSS in same component, ABS64 points into BSS.
 # use explicit branch fixups, avoid assumptions about short displacement
 a=Image();h,L,j=a.h,a.label,a.rel
 h('48b80000000000000000 803800');j('0f85','bad');h('c6002a 80382a');j('0f85','bad');h('31ff');j('e9','exit');L('bad');h('bf01000000');L('exit');h('b83c000000 0f05')
 yield 'partial-bss',wire([comp(a.finish()),comp(b'abc',2,1,4097)],[(0,2,1,4096,2,0)]),0,b''
 # NX stack: execute a RET byte placed onto current stack.
 yield 'exec-stack',wire([comp(bytes.fromhex('4883ec08 c60424c3 ffd4 31ff b83c000000 0f05'))]),-11,b''
 # Exact frozen SDK SHA core, R input and RW pure BSS digest.
 archive=R.parent/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
 profile=json.loads((R.parent/'r23a/profile.json').read_text());pin=next(e for e in profile['entries'] if e['path']=='lib/sha256.bin')
 with tarfile.open(archive,'r:gz') as t:raw=t.extractfile('lib/sha256.bin').read()
 assert len(raw)==pin['size'] and hashlib.sha256(raw).hexdigest()==pin['sha256']
 data=b'permission-separated-core'
 a=Image();h,L,j=a.h,a.label,a.rel
 h('48bf0000000000000000 be'+len(data).to_bytes(4,'little').hex()+' 48bb0000000000000000 4889da e800000000 85c0');j('0f85','bad')
 h('b801000000 bf01000000 4889de ba20000000 0f05 83f820');j('0f85','bad');h('31ff');j('e9','exit');L('bad');h('bf01000000');L('exit');h('b83c000000 0f05')
 yield 'sdk-sha256',wire([comp(a.finish(),align=16),comp(raw,align=64),comp(data,1),comp(b'',2,32,32)],[(0,2,2,0,2,0),(0,17,3,0,2,0),(0,29,1,0,1,0)]),0,hashlib.sha256(data).digest()
if __name__=='__main__':
 for name,b,code,want in requests():
  (R/'fixtures'/f'{name}.pzl').write_bytes(b)
