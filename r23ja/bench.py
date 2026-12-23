"""External matched I/J-A measurements; native executables unchanged during trials."""
import csv,os,runpy,statistics,subprocess as sp,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23i/test.py'))
A,stage,rec,image,target_pid,measure=(T[x] for x in ('A','stage','rec','image','target_pid','measure'))
def rss(pid):
    values={}
    for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
        if line.startswith(('Rss:','Pss:')):values[line.split(':')[0]]=int(line.split()[1])
    return values['Rss'],values['Pss']
def main():
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700);a=stage(root);A.operate(root,'activate',0,a.name)
        d=t/'data';d.mkdir(mode=0o700);r=rec(1,{1:b'one'});(d/'versions.pzt').write_bytes(image([r]));(d/'versions.pzt').chmod(0o600)
        exe={'I':R.parent/'r23i/launch-active','J':R/'launch-active'}
        with (R/'run/benchmark.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(('repeat','pair','order','I_wall_ms','J_wall_ms','I_cpu_ms','J_cpu_ms','I_maxrss_kib','J_maxrss_kib'))
            for rep in range(2):
                rows=[]
                for i in range(30):
                    order=('I','J') if i%2==0 else ('J','I')
                    vals={k:measure([exe[k],root,'1',a.name,'store-check',d]) for k in order}
                    row=tuple(vals[k][j] for j in range(3) for k in ('I','J'));rows.append(row);w.writerow((rep+1,i+1,'/'.join(order),*row))
                print('repeat',rep+1,'I/J wall CPU maxRSS medians',*[round(statistics.median(x),3) for x in zip(*rows)])
        rows=[]
        for i in range(10):
            order=('I','J') if i%2==0 else ('J','I')
            for k in order:
                d=t/f'live-{i}-{k}';d.mkdir(mode=0o700)
                p=sp.Popen([exe[k],root,'1',a.name,'store-commit',d],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
                try:
                    child=target_pid(p);r0=rss(p.pid);r1=rss(child)
                    out,err=p.communicate(r,timeout=5);assert (p.returncode,out,err)==(0,b'',b'')
                    rows.append((i+1,k,*r0,*r1))
                finally:
                    if p.poll() is None:p.kill();p.wait()
        with (R/'run/live-memory.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(('pair','implementation','coordinator_rss_kib','coordinator_pss_kib','target_rss_kib','target_pss_kib'));w.writerows(rows)
        for k in ('I','J'):
            a=[row[2:] for row in rows if row[1]==k]
            print(k,'coordinator RSS/PSS then target RSS/PSS medians KiB',*[statistics.median(x) for x in zip(*a)])
if __name__=='__main__':main()
