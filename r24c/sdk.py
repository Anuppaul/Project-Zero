"""External deployment helper: extract only four pinned original SDK executables."""
import hashlib,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ARCHIVE=ROOT.parent/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
PINS={
'store-check':'ba8c08a6c33a4dbcc5d73134afc42dc29b3beb45969c937df01093545aa68e7e',
'store-commit':'a4e6c1da0240b8b3f96510185121e49f11485dec1513d31e1fdc50bd68489da4',
'store-get':'10291948be286fb028a9ac6263199d72957810eef142e60cf6bc74f77954ee56',
'store-recover':'8ad79fb8ff1fcfcadb2632734c9ed2b6113be5ae6e86deb90293e716ec692361'}
def extract(dest):
 dest=Path(dest);dest.mkdir(mode=0o700,parents=True,exist_ok=False)
 with tarfile.open(ARCHIVE,'r:gz') as t:
  for name,digest in PINS.items():
   m=t.getmember('bin/'+name)
   assert m.isfile() and m.size==1834
   b=t.extractfile(m).read();assert hashlib.sha256(b).hexdigest()==digest
   p=dest/name
   with p.open('xb') as f:f.write(b)
   p.chmod(0o700)
 return dest
if __name__=='__main__':
 import sys
 extract(sys.argv[1])
