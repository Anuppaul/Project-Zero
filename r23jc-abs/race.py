"""External controlled pre-wait stop; real kernel expiry, both byte-authored probes."""
import csv,os,runpy,signal,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23i/test.py'));A,stage,rec,image,target_pid=(T[k] for k in ('A','stage','rec','image','target_pid'))
L=runpy.run_path(str(R.parent/'r23ja/lifecycle.py'));locked=L['locked']
def stopped(p):
    pid,st=os.waitpid(p.pid,os.WUNTRACED)
    assert pid==p.pid and os.WIFSTOPPED(st) and os.WSTOPSIG(st)==signal.SIGSTOP
def timerfds(pid):
    return [x for x in Path(f'/proc/{pid}/fd').iterdir() if os.readlink(x)=='anon_inode:[timerfd]']
def main():
    L['subreaper']();rows=[]
    dest=Path(sys.argv[1])
    for impl,exe in [('relative',R.parent/'r23jc/wait-probe'),('absolute',R/'wait-probe')]:
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);root=t/'parent';root.mkdir(mode=0o700);a=stage(root);A.operate(root,'activate',0,a.name)
            state=(root/A.STATE).read_bytes();pending=root/A.PENDING;pending.write_bytes(b'pending');pending.chmod(0o600)
            d=t/'data';d.mkdir(mode=0o700);j=d/'versions.pzt';prior=image([rec(1,{1:b'prior'})]);j.write_bytes(prior);j.chmod(0o600)
            begin=time.monotonic();p=sp.Popen([exe,root,'1',a.name,'store-commit',d],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE);child=None
            try:
                stopped(p);p.send_signal(signal.SIGCONT);stopped(p)
                child=target_pid(p);assert locked(root)
                assert not timerfds(child),'timerfd leaked across target exec'
                fds=timerfds(p.pid)
                assert len(fds)==(1 if impl=='absolute' else 0)
                stopped_ms=(time.monotonic()-begin)*1000
                assert stopped_ms<1000
                time.sleep(max(0,begin+10.25-time.monotonic()))
                ticks=None
                if fds:
                    info=Path(f'/proc/{p.pid}/fdinfo/{fds[0].name}').read_text()
                    fields={line.split(':',1)[0]:line.split(':',1)[1].strip() for line in info.splitlines() if ':' in line}
                    assert fields['clockid']=='1' and int(fields['settime flags'],16)&1
                    ticks=int(fields['ticks']);assert ticks>=1
                assert p.poll() is None and locked(root) and j.read_bytes()==prior
                resume=time.monotonic();p.send_signal(signal.SIGCONT);p.wait(timeout=15)
                elapsed=(time.monotonic()-begin)*1000;resume_ms=(time.monotonic()-resume)*1000
                out,err=p.communicate();assert (p.returncode,out,err)==(126,b'',b'active launch refused: target timed out; effects may be committed\n')
                assert not Path(f'/proc/{child}').exists();child=None
                assert not locked(root) and j.read_bytes()==prior and not (d/'.pz-txn-pending').exists()
                assert (root/A.STATE).read_bytes()==state and pending.read_bytes()==b'pending'
                if impl=='relative':assert 8000<=resume_ms<=12000 and elapsed>=18250, (resume_ms,elapsed)
                else:assert resume_ms<1000 and elapsed<12000,(resume_ms,elapsed)
                rows.append((impl,stopped_ms,(resume-begin)*1000,resume_ms,elapsed,ticks,p.returncode))
                print(impl,'stop ms',round(stopped_ms,3),'resume-to-reaped ms',round(resume_ms,3),'total wall ms',round(elapsed,3),'timer ticks',ticks,flush=True)
            finally:L['cleanup'](p,child)
    with dest.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(('implementation','prewait_stop_ms','resume_ms','resume_to_exit_ms','total_wall_ms','timer_ticks_while_stopped','status'));w.writerows(rows)
    print('TOTAL 2 pre-wait race cases; exact timeout, child reaped, prior state/journal and lock release')
if __name__=='__main__':main()
