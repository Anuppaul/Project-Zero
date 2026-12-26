"""External detached bootstrap identity record; not an archive member."""
import argparse,json
from pathlib import Path
from verify_package import dump,sha
R=Path(__file__).resolve().parent
def build(out,source=R):
 release=json.loads((source/'dist/release.json').read_bytes())
 entries=[]
 for name in ('dbes-control-deploy','dbes-control-recovery'):
  b=(source/name).read_bytes();hx=(source/(name+'.hex')).read_bytes()
  assert bytes.fromhex(hx.decode())==b
  entries.append(dict(path=name,size=len(b),mode=0o755,sha256=sha(b),hex_path=name+'.hex',hex_size=len(hx),hex_sha256=sha(hx)))
 data=dict(format='PZDBES-CONTROL-BOOTSTRAP-1',status='digest-pinned-public-lab-only',archive=release['archive'],archive_sha256=release['archive_sha256'],manifest_sha256=release['manifest_sha256'],native_bootstrap=entries,trust='Obtain these identities independently via a trusted channel. No package signature or production trust claim.')
 out.write_bytes(dump(data))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path,default=R);a=p.parse_args();build(a.out,a.source)
