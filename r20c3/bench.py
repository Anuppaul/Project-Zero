"""Matched process benchmarks; compile only C comparisons."""
import csv, hashlib, os, resource, statistics, subprocess as sp, sys, tempfile, time
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
root=Path(__file__).resolve().parent
spec=spec_from_file_location('c1bench',root.parent/'r20c/bench.py')
c1=module_from_spec(spec);spec.loader.exec_module(c1)
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    affinity=os.sched_getaffinity(0)
    os.sched_setaffinity(0,{min(affinity)})
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d); builds={}
        simd64=tmp/'simd64.c'
        simd64.write_text((root.parent/'r20c2/baseline.c').read_text().replace('b[16384]','b[65536]'))
        for app in ('stats','audit'):
            b={'C3':root/app,'C2':root.parent/'r20c2'/app}
            if app=='stats':b['C3-16KiB']=root/'attempt3/stats'
            for name,source,flags in [
                ('C-SIMD',root.parent/'r20c2/baseline.c',['-DSIMD']),
                ('C-SIMD-64KiB',simd64,['-DSIMD']),
                ('C-AVX2',root/'baseline.c',[]),
                ('C-AVX2-lookup',root/'baseline.c',['-DLOOKUP']),
                ('C-AVX2-64KiB',root/'baseline.c',['-DLOOKUP','-DREAD_SIZE=65536'])]:
                path=tmp/(app+name)
                sp.run(['cc','-O3','-s',*flags,*(['-DAUDIT'] if app=='audit' else []),source,'-o',path],check=True)
                b[name]=path
            builds[app]=b
        with (out/'environment.txt').open('x') as f:
            for cmd in (['uname','-srmo'],['getconf','GNU_LIBC_VERSION'],['cc','--version']):
                print(sp.check_output(cmd,text=True).splitlines()[0],file=f)
            print('CPU pinned to',min(affinity),'of allowed',len(affinity),'logical CPUs; shared host, warm page cache.',file=f)
            info=Path('/proc/cpuinfo').read_text().splitlines()
            print(next((x for x in info if x.startswith('model name')),'CPU model unavailable'),file=f)
            print('AVX2 exposed:',any('avx2' in l.split() for l in info if l.startswith('flags')),file=f)
            for app,b in builds.items():
                for name,path in b.items():
                    print(app,name,path.stat().st_size,'bytes',hashlib.sha256(path.read_bytes()).hexdigest(),c1.dependencies(path),file=f)
        data_sets=c1.fixtures()
        data_sets.update({'text64':c1.repeat(b'Project Zero: words, lines and bytes.\nNative components\twork.\n',64*1024*1024),'word64':b'\x80'*(64*1024*1024)})
        with (out/'samples.csv').open('x') as f,(out/'fixtures.csv').open('x') as ff:
            w=csv.writer(f,lineterminator='\n');w.writerow(['app','fixture','round','position','build','wall_ns','cpu_seconds'])
            fw=csv.writer(ff,lineterminator='\n');fw.writerow(['fixture','bytes','sha256','stats','crc'])
            for name,data in data_sets.items():
                path=tmp/'input';path.write_bytes(data)
                crc,stats=c1.mod.oracle(data);fw.writerow([name,len(data),hashlib.sha256(data).hexdigest(),stats.decode().strip(),crc.decode().strip()])
                for app,b in builds.items():
                    if app=='audit' and name.endswith('64'):continue
                    expected=stats if app=='stats' else stats.rstrip()+b' '+crc
                    names=list(b);n=len(names)
                    orders=[seq[i:]+seq[:i] for seq in (names,names[::-1]) for i in range(n)]*(2 if app=='stats' else 1)
                    for i,order in enumerate(orders):
                        for pos,build in enumerate(order):
                            with path.open('rb') as fd:
                                c=cpu();t=time.monotonic_ns()
                                p=sp.run([b[build]],stdin=fd,capture_output=True,timeout=10)
                                elapsed=time.monotonic_ns()-t;used=cpu()-c
                            assert (p.returncode,p.stdout,p.stderr)==(0,expected,b''),(app,name,build,p)
                            w.writerow([app,name,i,pos,build,elapsed,f'{used:.9f}'])
                    print(app,name,len(orders)*n,'checked launches',flush=True)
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
