"""External benchmark. Only C comparison is compiled."""
import csv,hashlib,os,resource,statistics,subprocess as sp,sys,tempfile,time
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
root=Path(__file__).resolve().parent
spec=spec_from_file_location('c1bench',root.parent/'r20c/bench.py')
c1=module_from_spec(spec);spec.loader.exec_module(c1)
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime
def blocked_memory(exe,expected):
    p=sp.Popen([exe],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        proc=Path('/proc')/str(p.pid)
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            if p.poll() is not None:raise RuntimeError('early exit')
            if (proc/'wchan').read_text().strip() in ('pipe_read','anon_pipe_read'):break
            time.sleep(.002)
        else:raise RuntimeError('could not confirm blocked read')
        m={l.split(':',1)[0]:int(l.split()[1]) for l in (proc/'smaps_rollup').read_text().splitlines() if l.startswith(('Rss:','Pss:'))}
        stdout,stderr=p.communicate(input=b'a b\n',timeout=3)
        assert (p.returncode,stdout,stderr)==(0,expected,b'')
        return m['Rss'],m['Pss']
    finally:
        if p.poll() is None:p.kill();p.communicate()
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        builds={}
        for app in ('stats','audit'):
            b={'C2':root/app}
            if app=='stats': b.update({'B':root.parent/'r20b/stats','C1':root.parent/'r20c/stats'})
            for name,flags in [('C-O2',['-O2']),('C-O3',['-O3','-march=native']),('C-SIMD',['-O3','-DSIMD'])]:
                path=tmp/(app+name)
                source=root.parent/'r20/baseline.c' if app=='stats' and name!='C-SIMD' else root/'baseline.c'
                args=['cc',*flags,'-s',*(['-DAUDIT'] if app=='audit' else []),source,'-o',path]
                sp.run(args,check=True);b[name]=path
            builds[app]=b
        with (out/'environment.txt').open('x') as f:
            for cmd in (['uname','-srmo'],['getconf','GNU_LIBC_VERSION'],['cc','--version']):
                print(sp.check_output(cmd,text=True).splitlines()[0],file=f)
            print('Available logical CPUs:',len(os.sched_getaffinity(0)),file=f)
            info=Path('/proc/cpuinfo').read_text().splitlines()
            print(next((x for x in info if x.startswith('model name')),'CPU model unavailable'),file=f)
            print('POPCNT exposed:',any('popcnt' in l.split() for l in info if l.startswith('flags')),file=f)
            print('No CPU pinning or cache flush. GCC conventional baseline only.',file=f)
            for app,b in builds.items():
                for name,path in b.items():
                    print(app,name,path.stat().st_size,'bytes',hashlib.sha256(path.read_bytes()).hexdigest(),c1.dependencies(path),file=f)
        with (out/'samples.csv').open('x') as f,(out/'fixtures.csv').open('x') as ff:
            w=csv.writer(f,lineterminator='\n');w.writerow(['app','fixture','round','position','build','wall_ns','cpu_seconds'])
            fw=csv.writer(ff,lineterminator='\n');fw.writerow(['fixture','bytes','sha256','stats','crc'])
            for name,data in c1.fixtures().items():
                path=tmp/'input';path.write_bytes(data)
                crc,stats=c1.mod.oracle(data);fw.writerow([name,len(data),hashlib.sha256(data).hexdigest(),stats.decode().strip(),crc.decode().strip()])
                for app,b in builds.items():
                    expected=stats if app=='stats' else stats.rstrip()+b' '+crc
                    names=list(b);n=len(names)
                    # Every build occupies every position twice; reverse rotation balances adjacency.
                    orders=[seq[i:]+seq[:i] for seq in (names,names[::-1]) for i in range(n)]
                    for i,order in enumerate(orders):
                        for pos,build in enumerate(order):
                            with path.open('rb') as fd:
                                c=cpu();t=time.monotonic_ns()
                                p=sp.run([b[build]],stdin=fd,capture_output=True,timeout=10)
                                wall=time.monotonic_ns()-t;used=cpu()-c
                            assert (p.returncode,p.stdout,p.stderr)==(0,expected,b''),(app,name,build,p)
                            w.writerow([app,name,i,pos,build,wall,f'{used:.9f}'])
                    print(app,name,len(orders)*n,'verified launches',flush=True)
        with (out/'memory.csv').open('x') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['app','round','build','rss_kib','pss_kib'])
            crc,stats=c1.mod.oracle(b'a b\n')
            for app,b in builds.items():
                expected=stats if app=='stats' else stats.rstrip()+b' '+crc
                for i in range(6):
                    for name in (list(b) if i%2==0 else list(b)[::-1]):
                        w.writerow([app,i,name,*blocked_memory(b[name],expected)])
def summarize(out):
    rows=list(csv.DictReader((out/'samples.csv').open()))
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['app','fixture','build','n','median_wall_ms','median_cpu_ms','min_wall_ms','max_wall_ms'])
    for key in dict.fromkeys((r['app'],r['fixture'],r['build']) for r in rows):
        rs=[r for r in rows if (r['app'],r['fixture'],r['build'])==key]
        t=[int(r['wall_ns'])/1e6 for r in rs];c=[float(r['cpu_seconds'])*1000 for r in rs]
        w.writerow([*key,len(rs),*[f'{v:.4f}' for v in (statistics.median(t),statistics.median(c),min(t),max(t))]])
if __name__=='__main__':
    out=Path(sys.argv[1])
    if len(sys.argv)>2 and sys.argv[2]=='summary':summarize(out)
    else:main(out)
