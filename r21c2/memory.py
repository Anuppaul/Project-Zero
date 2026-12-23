"""Sample /proc while the commit is blocked waiting for its next transaction.
External observer, not part of native executable."""
import csv,fcntl,os,subprocess as sp,sys,tempfile,time
from pathlib import Path
from layout import ROOT
sys.path.insert(0,str(ROOT.parent/'r21c'))
from test import rec,image,CURRENT
def main():
    w=csv.writer(sys.stdout,lineterminator='\n');w.writerow(['build','prior_generations','VmRSS_kib','VmHWM_kib','shared_library_mappings','unique_shared_library_files'])
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);builds={'R21-C':ROOT.parent/'r21c'/'commit','Native-static':ROOT/'commit'}
        for label,flags in [('C-dynamic',[]),('C-static',['-static'])]:
            p=d/label;sp.run(['cc','-O3','-march=native','-s',*flags,'-DMODE=0',ROOT.parent/'r21c'/'baseline.c','-o',p],check=True);builds[label]=p
        (d/CURRENT).write_bytes(image([rec(i,{k:bytes([i%256])*240 for k in range(1,16)}) for i in range(1,256)]))
        for name,exe in builds.items():
            p=sp.Popen([exe,d],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
            try:
                base=Path(f'/proc/{p.pid}');end=time.monotonic()+5
                while time.monotonic()<end:
                    if p.poll() is not None:raise RuntimeError(f'early exit {name}')
                    fd=os.open(d,os.O_DIRECTORY)
                    try:
                        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);held=False
                        except BlockingIOError:held=True
                    finally:os.close(fd)
                    state=next(line for line in (base/'status').read_text().splitlines() if line.startswith('State:'))
                    if held and 'S (sleeping)' in state:
                        time.sleep(.05)
                        state=next(line for line in (base/'status').read_text().splitlines() if line.startswith('State:'))
                        if 'S (sleeping)' in state:break
                    time.sleep(.005)
                else:raise RuntimeError('did not observe blocked transaction input')
                status=dict((line.split(':',1)[0],line.split(':',1)[1].strip()) for line in (base/'status').read_text().splitlines() if ':' in line)
                libs=[line.split(maxsplit=5)[-1] for line in (base/'maps').read_text().splitlines() if len(line.split(maxsplit=5))==6 and ('.so' in line.split(maxsplit=5)[-1])]
                w.writerow([name,255,status.get('VmRSS','?').split()[0],status.get('VmHWM','?').split()[0],len(libs),len(set(libs))])
                # EOF invalid commit, no publication.
                p.stdin.close();assert p.wait(timeout=5)==1
            finally:
                if p.poll() is None:p.kill();p.wait()
if __name__=='__main__':main()
