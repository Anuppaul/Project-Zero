"""Replay frozen suites against KW; generate test-only probes in temporary workspace."""
import pathlib,runpy,sys,tempfile
from layout import layout,R
def main(which,out):
 root=R.parent
 with tempfile.TemporaryDirectory(prefix='kw-replay-') as d:
  base=pathlib.Path(d);p=base/'r23kw';p.mkdir()
  (base/'r23g').symlink_to(root/'r23g',target_is_directory=True);(base/'r23jc-abs').symlink_to(root/'r23jc-abs',target_is_directory=True)
  ka=base/'r23ka';ka.mkdir()
  (p/'activate-native').symlink_to(R/'lifecycle-native')
  for n in ('created','written','file-synced','renamed','directory-synced','before-unlink','after-unlink','after-sync'):
   probe=p/('probe-'+n);probe.write_bytes(layout(n));probe.chmod(0o755)
   if n in ('created','written','file-synced','renamed','directory-synced'):(ka/probe.name).symlink_to(probe)
  if which=='ka':
   m=runpy.run_path(str(root/'r23ka/test.py'));f=m['main'];f.__globals__['R']=p;f(pathlib.Path(out))
  elif which=='kb':
   m=runpy.run_path(str(root/'r23kb/integration.py'));f=m['main'];f.__globals__.update(R=p,NATIVE=[R/'lifecycle-native']);f(out)
  elif which=='kc':
   m=runpy.run_path(str(root/'r23kc/integration.py'));f=m['main'];f.__globals__.update(R=p,KC=[R/'lifecycle-native'],KA=[R/'lifecycle-native'],KB=[R/'lifecycle-native']);f(out)
  else:raise ValueError(which)
if __name__=='__main__':main(*sys.argv[1:])
