"""External balanced matched launch/compatibility and live native memory tests."""
import csv,os,runpy,statistics,subprocess as sp,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23i/test.py'))
A,stage,rec,image,target_pid,measure=(T[k] for k in ('A','stage','rec','image','target_pid','measure'))
def rss(pid):
    values={}
    for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
        if line.startswith(('Rss:','Pss:')):values[line.split(':')[0]]=int(line.split()[1])
    return values['Rss'],values['Pss']
def main():
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700);a=stage(root);A.operate(root,'activate',0,a.name)
        d=t/'data';d.mkdir(mode=0o700);r=rec(1,{1:b'one'});(d/'versions.pzt').write_bytes(image([r]));(d/'versions.pzt').chmod(0o600)
        exe={'H':[sys.executable,R.parent/'r23h/launch.py'],'I':[R.parent/'r23i/launch-active'],
             'JA':[R.parent/'r23ja/launch-active'],'JB':[R/'launch-active']}
        cwd=Path.cwd()
        try:
            os.chdir(t)
            with (R/'run/benchmark.csv').open('w',newline='') as f:
                w=csv.writer(f);w.writerow(('workload','repeat','group','order','implementation','wall_ms','cpu_ms','maxrss_kib'))
                for workload,keys in (('canonical',('H','I','JA','JB')),('normalized-relative',('H','JB'))):
                    for rep in range(2):
                        rows={k:[] for k in keys}
                        tail=[root,'1',a.name,'store-check',d] if workload=='canonical' else ['parent',' +0_1 ',a.name,'store-check',d]
                        for i in range(20):
                            shift=i%len(keys);order=keys[shift:]+keys[:shift]
                            if rep:order=order[::-1]
                            for k in order:
                                v=measure([*exe[k],*tail]);rows[k].append(v);w.writerow((workload,rep+1,i+1,'/'.join(order),k,*v))
                        for k in keys:
                            print(workload,'repeat',rep+1,k,'wall CPU maxRSS medians',*[round(statistics.median(x),3) for x in zip(*rows[k])])
        finally:os.chdir(cwd)
        rows=[]
        for i in range(8):
            keys=tuple(exe);shift=i%len(keys);order=keys[shift:]+keys[:shift]
            for k in order:
                d=t/f'live-{i}-{k}';d.mkdir(mode=0o700)
                p=sp.Popen([*exe[k],root,'1',a.name,'store-commit',d],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
                try:
                    child=target_pid(p);r0=rss(p.pid);r1=rss(child)
                    out,err=p.communicate(r,timeout=5);assert (p.returncode,out,err)==(0,b'',b'')
                    assert (d/'versions.pzt').read_bytes()==image([r])
                    rows.append((i+1,k,*r0,*r1))
                finally:
                    if p.poll() is None:p.kill();p.wait()
        with (R/'run/live-memory.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(('group','implementation','coordinator_rss_kib','coordinator_pss_kib','target_rss_kib','target_pss_kib'));w.writerows(rows)
        for k in exe:
            a=[row[2:] for row in rows if row[1]==k]
            print(k,'coordinator RSS/PSS then target RSS/PSS medians KiB',*[statistics.median(x) for x in zip(*a)])
if __name__=='__main__':main()
