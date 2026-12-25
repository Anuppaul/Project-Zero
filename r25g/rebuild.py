"""External deterministic rebuild and ELF program-header dependency audit; no compilation."""
import hashlib,struct,subprocess as sp,sys,tempfile
from pathlib import Path
from core_layout import R,PIN,manifest_bytes,blobs
SCRIPTS={'receive':'r24a/decoder_layout.py','link1':'r25a/link_layout.py','link':'r25b/link_layout.py','inspect':'r25c/inspect_layout.py','patch':'r25d/patch_layout.py','flow':'r25e/flow_layout.py','repr':'r25f/repr_layout.py','core':'r25g/core_layout.py'}
def static(b):
 assert b[:4]==b'\x7fELF' and b[4:7]==b'\2\1\1'
 phoff=struct.unpack_from('<Q',b,32)[0];phsize,n=struct.unpack_from('<HH',b,54)
 assert phsize==56
 ph=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*phsize) for i in range(n)]
 assert all(x[0] not in (2,3) and not(x[0]==1 and x[1]&3==3) for x in ph)
 assert any(x[0]==0x6474e551 and x[1]==6 for x in ph)
def main():
 pins=blobs();pins['core']=(R/'pz-core').read_bytes()
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for k,p in SCRIPTS.items():
   out=t/k;sp.run([sys.executable,R.parent/p,out],check=True,stdout=sp.DEVNULL)
   b=out.read_bytes();assert b==pins[k] and out.stat().st_mode&0o111
   static(b)
   print(k,len(b),hashlib.sha256(b).hexdigest(),'byte-identical, no PT_INTERP/PT_DYNAMIC, no RWX, NX stack')
 assert manifest_bytes()==(R/'manifest.json').read_bytes()
 assert pins['core']==bytes.fromhex((R/'pz-core.hex').read_text())
 for k,(path,_) in PIN.items():
  b=(R.parent/path).read_bytes();assert b==pins[k]
 print('All eight native executables rebuilt; embedded pins and manifest match.')
if __name__=='__main__':main()
