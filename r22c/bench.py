"""Matched socketpair mode. Conventional C compiled only for comparison.
Broker creates socketpair outside measurement; all variants same pin and payload.
"""
import csv,hashlib,os,pathlib,random,resource,socket,statistics,subprocess as sp,sys,tempfile,time
from test import ROOT,result,fdargs
NAMES=('native','C-dynamic','C-static')
def usage():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return (r.ru_utime+r.ru_stime)*1000
def trial(exes,d,memory=False):
    a,b=socket.socketpair();c,s=exes;cpu=usage();t=time.perf_counter_ns()
    p=sp.Popen(fdargs(s,a),pass_fds=[a.fileno()],stdout=sp.PIPE,stderr=sp.PIPE);a.close()
    try:
        assert p.stdout.readline()==b'READY\n';ready=time.perf_counter_ns()
        if memory:
            roll=pathlib.Path(f'/proc/{p.pid}/smaps_rollup').read_text()
            rss,pss=[int(next(line.split()[1] for line in roll.splitlines() if line.startswith(k+':'))) for k in ('Rss','Pss')]
            libs=set(line.split(maxsplit=5)[-1] for line in pathlib.Path(f'/proc/{p.pid}/maps').read_text().splitlines() if len(line.split(maxsplit=5))==6 and '.so' in line.split(maxsplit=5)[-1])
        begin=time.perf_counter_ns()
        r=sp.run(fdargs(c,b),pass_fds=[b.fileno()],input=d,capture_output=True,timeout=4);done=time.perf_counter_ns()
        assert (r.returncode,r.stdout,r.stderr)==(0,result(d),b'')
        b.close();assert p.wait(timeout=4)==0 and p.stdout.read()==b'' and p.stderr.read()==b''
        end=time.perf_counter_ns()
        return (rss,pss,len(libs)) if memory else ((ready-t)/1e6,(done-begin)/1e6,(end-t)/1e6,usage()-cpu)
    finally:
        b.close()
        if p.poll() is None:p.kill();p.wait()
        p.stdout.close();p.stderr.close()
def main(out,rounds):
    assert rounds>=6 and rounds%6==0;out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);builds={'native':(ROOT/'client',ROOT/'server')}
        for name,extra in [('C-dynamic',[]),('C-static',['-static'])]:
            paths=[]
            for mode in ('client','server'):
                p=t/f'{name}-{mode}'
                sp.run(['cc','-O3','-march=native','-s',*extra,*(['-DSERVER'] if mode=='server' else []),ROOT/'baseline.c','-o',p],check=True);paths.append(p)
            builds[name]=tuple(paths)
        affinity=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(affinity)})
        with (out/'environment.txt').open('x') as f:
            for cmd in (['uname','-srmo'],['getconf','GNU_LIBC_VERSION'],['cc','--version']):print(sp.check_output(cmd,text=True).splitlines()[0],file=f)
            print(f'One pinned logical CPU from {len(affinity)} allowed; {rounds} balanced rounds; socketpair created outside timing',file=f)
            for name,bs in builds.items():
                for mode,p in zip(('client','server'),bs):print(name,mode,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),file=f)
        rng=random.Random(2203)
        fixtures={'empty':b'','64B':rng.randbytes(64),'4096B_random':rng.randbytes(4096),'4096B_text':(b'Project Zero binary first.\n'*200)[:4096]}
        with (out/'fixtures.csv').open('x') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['fixture','bytes','sha256'])
            for name,data in fixtures.items():w.writerow([name,len(data),hashlib.sha256(data).hexdigest()])
        for exes in builds.values():
            for d in fixtures.values():trial(exes,d)
        with (out/'samples.csv').open('x') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['fixture','round','position','build','startup_ms','exchange_ms','end_to_end_ms','child_cpu_ms'])
            for name,data in fixtures.items():
                for i in range(rounds):
                    k=i%3;order=NAMES[k:]+NAMES[:k]
                    if (i//3)%2:order=order[::-1]
                    for pos,b in enumerate(order):w.writerow([name,i,pos,b,*[f'{v:.6f}' for v in trial(builds[b],data)]])
        with (out/'memory.csv').open('x') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['round','build','RSS_kib','PSS_kib','unique_shared_library_files'])
            for i in range(5):
                for b in NAMES:w.writerow([i,b,*trial(builds[b],fixtures['64B'],True)])
def summary(out):
    rows=list(csv.DictReader((out/'samples.csv').open()));w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['fixture','build','n','startup_median_ms','exchange_median_ms','end_to_end_median_ms','child_cpu_median_ms'])
    for fixture,b in dict.fromkeys((r['fixture'],r['build']) for r in rows):
        rs=[r for r in rows if r['fixture']==fixture and r['build']==b]
        w.writerow([fixture,b,len(rs),*[f'{statistics.median(float(r[k]) for r in rs):.6f}' for k in ('startup_ms','exchange_ms','end_to_end_ms','child_cpu_ms')]])
if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]);summary(out) if len(sys.argv)>2 and sys.argv[2]=='summary' else main(out,int(sys.argv[2]) if len(sys.argv)>2 else 36)
