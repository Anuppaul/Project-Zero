"""External paired healthy startup/CPU, contended waiting and live memory."""
import csv,fcntl,os,runpy,statistics,subprocess as sp,tempfile,threading,time
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23i/test.py'))
A,S,stage,rec,image,target_pid,measure=(T[k] for k in ('A','S','stage','rec','image','target_pid','measure'))
def rss(pid):
    d={}
    for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
        if line.startswith(('Rss:','Pss:')):d[line.split(':')[0]]=int(line.split()[1])
    return d['Rss'],d['Pss']
def main():
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700);a=stage(root);A.operate(root,'activate',0,a.name)
        d=t/'data';d.mkdir(mode=0o700);r=rec(1,{1:b'one'});j=d/'versions.pzt';j.write_bytes(image([r]));j.chmod(0o600);prior=j.read_bytes();pointer=(root/A.STATE).read_bytes()
        exe={'JB':R.parent/'r23jb/launch-active','JC':R/'launch-active'}
        def contended(cmd):
            _,fd=S.parent_fd(root);fcntl.flock(fd,fcntl.LOCK_EX);released=[]
            start=time.perf_counter_ns()
            def unlock():
                os.close(fd);released.append((time.perf_counter_ns()-start)/1e6)
            timer=threading.Timer(.15,unlock);timer.start()
            try:v=measure(cmd)
            finally:timer.join()
            assert len(released)==1 and 140<=v[0]<2000,(v,released)
            return (*v,released[0])
        with (R/'run/benchmark.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(('workload','repeat','pair','order','implementation','wall_ms','cpu_ms','maxrss_kib','fixture_release_ms'))
            for workload,n in (('healthy',30),('contended-150ms',12)):
                for rep in range(2):
                    rows={k:[] for k in exe}
                    for i in range(n):
                        order=('JB','JC') if (i+rep)%2==0 else ('JC','JB')
                        for k in order:
                            cmd=[exe[k],root,'1',a.name,'store-check',d]
                            v=(*measure(cmd),None) if workload=='healthy' else contended(cmd)
                            rows[k].append(v);w.writerow((workload,rep+1,i+1,'/'.join(order),k,*v))
                            assert j.read_bytes()==prior and (root/A.STATE).read_bytes()==pointer
                    for k in exe:
                        print(workload,'repeat',rep+1,k,'wall CPU maxRSS medians',*[round(statistics.median(x),3) for x in list(zip(*rows[k]))[:3]])
        rows=[]
        for i in range(10):
            order=('JB','JC') if i%2==0 else ('JC','JB')
            for k in order:
                d=t/f'live-{i}-{k}';d.mkdir(mode=0o700)
                p=sp.Popen([exe[k],root,'1',a.name,'store-commit',d],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
                try:
                    child=target_pid(p);r0=rss(p.pid);r1=rss(child)
                    out,err=p.communicate(r,timeout=5);assert (p.returncode,out,err)==(0,b'',b'')
                    assert (d/'versions.pzt').read_bytes()==image([r])
                    rows.append((i+1,k,*r0,*r1))
                finally:
                    if p.poll() is None:p.kill();p.wait()
        with (R/'run/live-memory.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(('pair','implementation','coordinator_rss_kib','coordinator_pss_kib','target_rss_kib','target_pss_kib'));w.writerows(rows)
        for k in exe:
            vals=[row[2:] for row in rows if row[1]==k]
            print(k,'live coordinator RSS/PSS then target RSS/PSS medians KiB',*[statistics.median(x) for x in zip(*vals)])
if __name__=='__main__':main()
