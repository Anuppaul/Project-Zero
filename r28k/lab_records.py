"""External PUBLIC-LAB-ONLY fixed workflow record fixture. No authority mutation.

This tool uses the known, public R28-H deterministic test oracle, not
production key custody. It emits composite records to stdout; only the
native transition manager can perform the separate explicit mutation.
"""
import argparse,os,pathlib,stat,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28h'))
import test as H
sys.path.pop(0)
FLOWS={
 'activate-baseline':(1,1,0,2),
 'activate-current':(1,2,0,2),
 'upgrade-current':(2,2,1,3),
 'rollback-baseline':(3,1,0,4),
 'deactivate-baseline':(4,0,0,5),
 'deactivate-current-only':(2,0,0,3),
}
def owned(p):
 s=p.lstat()
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or stat.S_IMODE(s.st_mode)!=0o700:raise ValueError('private owned directory required')
 return s.st_dev,s.st_ino
def records(p,a,step):
 if owned(p)==owned(a):raise ValueError('distinct authority directories required')
 k=H.keys(p,a)
 if step=='bootstrap':return k+H.anchor(p,a,1,k)
 gen,cur,prev,seq=FLOWS[step]
 for v in (cur,prev):
  if v:H.check_tree(p,v)
 s=H.state(p,gen,cur,prev)
 return s+H.anchor(p,a,seq,k,s)
def main():
 p=argparse.ArgumentParser(description='PUBLIC LAB ONLY: emit fixed test composite records, not production signatures')
 p.add_argument('--parent',type=pathlib.Path,required=True);p.add_argument('--anchor',type=pathlib.Path,required=True)
 p.add_argument('step',choices=('bootstrap',*FLOWS))
 a=p.parse_args()
 try:b=records(a.parent,a.anchor,a.step)
 except (OSError,ValueError,AssertionError) as e:p.exit(1,'refused lab fixture: '+str(e)+'\n')
 sys.stdout.buffer.write(b)
if __name__=='__main__':main()
