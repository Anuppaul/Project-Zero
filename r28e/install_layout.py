"""External reuse of exact R28-B layouts with RC2 catalog, no new runtime parser."""
import sys,pathlib,hashlib
import catalog as C
def layout(kind,probe=None):
 assert kind in ('deploy','recovery')
 m=C.load('r28b/'+kind+'_layout.py','_rc2_'+kind)
 assert m.bundle is C.bundle
 return m.layout(probe)
if __name__=='__main__':
 kind=sys.argv[1];p=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else C.R/('dbes-'+kind+'-rc2')
 b=layout(kind,sys.argv[3] if len(sys.argv)>3 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
