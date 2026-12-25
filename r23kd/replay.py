"""Replay frozen suites, substituting KD at executable boundaries only."""
import pathlib,runpy,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
def main(which,out):
 if which=='ka':
  m=runpy.run_path(str(R.parent/'r23ka/test.py'));f=m['main']
  with tempfile.TemporaryDirectory(prefix='.kd-replay-',dir=R.parent) as d:
   p=pathlib.Path(d);(p/'activate-native').symlink_to(R/'lifecycle-native')
   for n in ('created','written','file-synced','renamed','directory-synced'):(p/('probe-'+n)).symlink_to(R/('probe-'+n))
   f.__globals__['R']=p;f(pathlib.Path(out))
 elif which=='kb':
  m=runpy.run_path(str(R.parent/'r23kb/integration.py'));f=m['main']
  f.__globals__.update(R=R,NATIVE=[R/'lifecycle-native']);f(out)
 elif which=='kc':
  m=runpy.run_path(str(R.parent/'r23kc/integration.py'));f=m['main']
  f.__globals__.update(R=R,KC=[R/'lifecycle-native'],KA=[R/'lifecycle-native'],KB=[R/'lifecycle-native']);f(out)
 else:raise ValueError(which)
if __name__=='__main__':main(*sys.argv[1:])
