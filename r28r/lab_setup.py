"""External public-lab fixture installation; never production/key provisioning."""
if not __debug__:raise RuntimeError("Do not run acceptance tools with Python optimization enabled.")
import importlib.util,json,os,pathlib,subprocess as sp,sys
ROOT=pathlib.Path(__file__).resolve().parents[1];R=ROOT/'r28r'
sys.path.insert(0,str(ROOT/'r28o'))
import test_host as T
sys.path.pop(0)
spec=importlib.util.spec_from_file_location('_q_delivery',ROOT/'r28q/delivery.py')
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
ACTIVE=T.H.C.DEST;LEGACY=T.H.A.DEST
CONTROL=Q.K.DEST;OVERLAY=Q.N.DEST;KIT=Q.P.DEST
EXE=ROOT/'r28q/dbes-release-run'
def dirs(base):
 base=pathlib.Path(base).resolve()
 return base/'administrative',base/'managed',base/'anchor',base/'release'
def launcher(base,out):
 c,p,a,_=dirs(base)
 return ['-I','-B',str(c/KIT/'launch/host_launch.py'),'--overlay-parent',str(c),'mcp','--control',str(c),'--parent',str(p),'--anchor',str(a),'--out',str(out)]
def dispatch(c,r,cmd,data=b'',code=0,want=None):
 z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" "$4"','release',c,r,EXE,cmd],input=data,capture_output=True,timeout=60,env=T.H.ENV)
 assert z.returncode==code and not z.stderr and (want is None or z.stdout==want),(cmd,z.returncode,z.stdout[:100],z.stderr[:100])
 return z.stdout
def native(base,selector,data=b'',code=0,want=None):
 c,p,a,_=dirs(base)
 return T.invoke(c,p,a,c/OVERLAY/'r28l/dbes-control-run',selector,data,want,code)
def exact(base):
 c,p,a,r=dirs(base);f=Q.verify(r)
 for n,(_,archive,h,m,_) in Q.PLANES.items():
  mod={'control':Q.K,'overlay':Q.N,'launch':Q.P}[n];files,ds,_,_=mod.validate(f[archive],h,m);mod.verify_installed(files,ds,c/mod.DEST)
 T.H.check_tree(p,1);T.H.check_tree(p,2)
def setup(base):
 base=pathlib.Path(base).resolve();base.mkdir(mode=0o700);c,p,a,r=dirs(base)
 for d in (c,p,a):d.mkdir(mode=0o700)
 Q.assemble(r);dispatch(c,r,'verify',want=('VERIFIED '+Q.sha((r/'DELIVERY.json').read_bytes())+'\n').encode())
 for plane in Q.PLANES:
  for operation in ('admit','stage','publish','inspect'):dispatch(c,r,plane+'-'+operation)
 for cmd in ('rc2-stage','rc2-publish','current-stage','current-publish'):native(base,cmd)
 k=T.H.keys(p,a);an=T.H.anchor(p,a,1,k);native(base,'transition-keyring-bootstrap',k+an,want=k)
 s=T.H.state(p,1,2);an=T.H.anchor(p,a,2,k,s);native(base,'transition-activate',s+an,want=s)
 native(base,'transition-status',want=s);native(base,'transition-core-version',want=T.H.VERSION)
 snapshot=native(base,'author-authority-snapshot',want=s+k+an)
 assert len(snapshot)==712
 # Only private per-install digest is passed to independent client; not published.
 (base/'context.json').write_text(json.dumps({'authority_snapshot_sha256':Q.sha(snapshot)},sort_keys=True)+'\n');(base/'context.json').chmod(0o600)
 exact(base)
 return base
if __name__=='__main__':
 setup(pathlib.Path(sys.argv[1]));print('Native unified lab fixture installed, activated and verified.')
