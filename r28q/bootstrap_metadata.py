"""External detached bootstrap metadata reproducible from final byte artifacts."""
import argparse,pathlib
from delivery import R,dump,sha,catalog,MANIFEST,SOURCE_COMMIT
def build(out,source=R,manifest=R/'dist/DELIVERY.json'):
 b=(source/'dbes-release-run').read_bytes();hx=(source/'dbes-release-run.hex').read_bytes();m=manifest.read_bytes()
 assert bytes.fromhex(hx.decode())==b and sha(m)==catalog()[MANIFEST]['sha256']
 value={'format':'PZDBES-FLAT-DELIVERY-BOOTSTRAP-1','status':'digest-pinned-public-lab-only','source_commit':SOURCE_COMMIT,
  'delivery_manifest_sha256':sha(m),'delivery_file_count':len(catalog()),'delivery_file_bytes':sum(e['size'] for e in catalog().values()),
  'native_dispatcher':{'path':'dbes-release-run','mode':493,'size':len(b),'sha256':sha(b),'hex_path':'dbes-release-run.hex','hex_size':len(hx),'hex_sha256':sha(hx)},
  'trust':'Obtain dispatcher and delivery identities independently. No production signature.'}
 out.write_bytes(dump(value))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--source',type=pathlib.Path,default=R);p.add_argument('--manifest',type=pathlib.Path,default=R/'dist/DELIVERY.json');a=p.parse_args();build(a.out,a.source,a.manifest)
