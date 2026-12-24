"""External paired startup-to-ack, wait4 CPU and held-lock memory."""
import csv,fcntl,os,statistics,subprocess as sp,sys,tempfile,time
from pathlib import Path
import runpy
T=runpy.run_path(str(Path(__file__).resolve().parent/"test.py"));A,stage,expected=(T[k] for k in ("A","stage","expected"))
R=Path(__file__).resolve().parent
def rss(pid):
    d={}
    for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
        if line.startswith(('Rss:','Pss:')):d[line.split(':')[0]]=int(line.split()[1])
    return d['Rss'],d['Pss']
def main():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);root.chmod(0o700);a,b=[stage(root).name for _ in range(2)]
        ptr=root/A.STATE
        heads={'G':[sys.executable,R.parent/'r23g/activate.py'],'KA':[R/'activate-native']}
        def prep(g):
            ptr.unlink(missing_ok=True)
            if g:ptr.write_bytes(expected(1,a,None));ptr.chmod(0o600)
        def cmd(k,g):return heads[k]+[root,'activate',str(g),b]
        def measured(k,g):
            prep(g);start=time.perf_counter_ns()
            p=sp.Popen(cmd(k,g),stdout=sp.PIPE,stderr=sp.PIPE)
            pid,status,ru=os.wait4(p.pid,0);wall=(time.perf_counter_ns()-start)/1e6;p.returncode=os.waitstatus_to_exitcode(status)
            out,err=p.communicate()
            assert (p.returncode,out,err)==(0,expected(g+1,b,a if g else None),b'') and ptr.read_bytes()==out
            return wall,(ru.ru_utime+ru.ru_stime)*1000,ru.ru_maxrss
        with (R/'run/benchmark.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(('workload','repeat','pair','order','implementation','wall_ms','cpu_ms','wait4_maxrss_kib'))
            for g in (0,1):
                for rep in range(2):
                    rows={k:[] for k in heads}
                    for i in range(30):
                        order=('G','KA') if (i+rep)%2==0 else ('KA','G')
                        for k in order:
                            v=measured(k,g);rows[k].append(v);w.writerow((g,rep+1,i+1,'/'.join(order),k,*v))
                    for k in heads:print(g,rep+1,k,*[round(statistics.median(x),3) for x in zip(*rows[k])],flush=True)
        with (R/'run/live-memory.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(('pair','implementation','rss_kib','pss_kib','sample_after_ms'))
            vals={k:[] for k in heads}
            for i in range(10):
                for k in (('G','KA') if i%2==0 else ('KA','G')):
                    prep(1);fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX)
                    start=time.monotonic();p=sp.Popen(cmd(k,1),stdout=sp.PIPE,stderr=sp.PIPE)
                    try:
                        time.sleep(.2);assert p.poll() is None
                        r=rss(p.pid);vals[k].append(r);w.writerow((i+1,k,*r,(time.monotonic()-start)*1000))
                    finally:os.close(fd)
                    out,err=p.communicate(timeout=10);assert (p.returncode,out,err)==(0,expected(2,b,a),b'')
            for k,v in vals.items():print('held lock',k,*[statistics.median(x) for x in zip(*v)],flush=True)
if __name__=='__main__':main()
