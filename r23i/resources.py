"""Live paired coordinator/child process footprint, external observer."""
import csv,os,runpy,statistics,subprocess as sp,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R/'test.py'));A=T['A'];stage=T['stage'];target_pid=T['target_pid'];rec=T['rec']
def rss(pid):
    values={}
    for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
        if line.startswith(('Rss:','Pss:')):values[line.split(':')[0]]=int(line.split()[1])
    return values['Rss'],values['Pss']
def run():
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700);a=stage(root);A.operate(root,'activate',0,a.name)
        for i in range(10):
            order=('H','I') if i%2==0 else ('I','H')
            for k in order:
                d=t/f'{i}-{k}';d.mkdir(mode=0o700)
                head=[sys.executable,R.parent/'r23h/launch.py'] if k=='H' else [R/'launch-active']
                p=sp.Popen([*head,root,'1',a.name,'store-commit',d],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
                try:
                    child=target_pid(p);r=rss(p.pid);c=rss(child)
                    out,err=p.communicate(rec(1,{1:b'x'}),timeout=5)
                    assert (p.returncode,out,err)==(0,b'',b'')
                    rows.append((i+1,k,*r,*c))
                finally:
                    if p.poll() is None:p.kill();p.wait()
    with (R/'run/live-memory.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(('pair','implementation','coordinator_rss_kib','coordinator_pss_kib','target_rss_kib','target_pss_kib'));w.writerows(rows)
    for k in ('H','I'):
        a=[row[2:] for row in rows if row[1]==k]
        print(k,'coordinator RSS/PSS then target RSS/PSS medians KiB',*[statistics.median(x) for x in zip(*a)])
if __name__=='__main__':run()
