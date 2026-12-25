"""New literal caller + independent frozen SHA-256 component. External fixture framing only."""
import hashlib,json,tarfile,sys
from pathlib import Path
from reference import wire
R=Path(__file__).resolve().parent
def requests():
 # explicit ABS64 to data; explicit REL32 call into separate function; nontrivial alignment
 c=[(bytes.fromhex('48be0000000000000000 e800000000 89c7 b83c000000 0f05'),16),(bytes.fromhex('b801000000 bf01000000 ba06000000 0f05 31c0 c3'),32),(b'core!\n',64)]
 yield 'hello',wire(c,[(0,2,2,0,2,0),(0,11,1,0,1,0)]),b'core!\n'
 # Negative REL32; entry not first component, entry offset nonzero.
 c=[(bytes.fromhex('31c0 c3'),64),(bytes.fromhex('90 e800000000 89c7 b83c000000 0f05'),16)]
 yield 'backward',wire(c,[(1,2,0,0,1,0)],(1,1)),b''
 archive=R.parent/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
 profile=json.loads((R.parent/'r23a/profile.json').read_text())
 pin=next(e for e in profile['entries'] if e['path']=='lib/sha256.bin')
 with tarfile.open(archive,'r:gz') as t:b=t.extractfile('lib/sha256.bin').read()
 assert len(b)==pin['size'] and hashlib.sha256(b).hexdigest()==pin['sha256']
 data=b'project-zero-core'
 # Caller independently authored byte instructions, buffer on stack. Function returns status.
 c=[(bytes.fromhex('4883ec20 48bf0000000000000000 be'+len(data).to_bytes(4,'little').hex()+' 4889e2 e800000000 85c0 751d b801000000 bf01000000 4889e6 ba20000000 0f05 31ff b83c000000 0f05 bf01000000 b83c000000 0f05'),16),(b,64),(data,16)]
 yield 'sha256',wire(c,[(0,6,2,0,2,0),(0,23,1,0,1,0)]),hashlib.sha256(data).digest()
if __name__=='__main__':
 for name,req,want in requests():
  (R/'fixtures'/f'{name}.pzl').write_bytes(req)
  (R/'fixtures'/f'{name}.expected').write_bytes(want)
