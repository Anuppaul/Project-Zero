"""External benchmark. Compilation exclusively for conventional C baseline."""
import csv, hashlib, itertools, os, random, resource, subprocess as sp, sys, tempfile, time
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
root=Path(__file__).resolve().parent
spec=spec_from_file_location('oracle',root.parent/'r20/test.py')
mod=module_from_spec(spec);spec.loader.exec_module(mod)
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime
def repeat(b,n):
    return (b*((n+len(b)-1)//len(b)))[:n]
def fixtures():
    n=8*1024*1024
    return {'empty':b'', 'random':random.Random(2042).randbytes(n),
            'text':repeat(b'Project Zero: words, lines and bytes.\nNative components\twork.\n',n),
            'whitespace':repeat(b' \n\t\r\v\f',n), 'word':b'\x80'*n}
def dependencies(exe):
    dynamic=sp.check_output(['readelf','-d',exe],text=True)
    needed=[l.split('[')[1].split(']')[0] for l in dynamic.splitlines() if '(NEEDED)' in l]
    paths={Path(l.split('=>')[1].strip().split()[0]).resolve() for l in sp.check_output(['ldd',exe],text=True).splitlines() if '=>' in l and l.split('=>')[1].strip().startswith('/')}
    return needed,len(paths),sum(p.stat().st_size for p in paths)
def blocked_memory(exe):
    p=sp.Popen([exe],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        proc=Path('/proc')/str(p.pid)
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            if p.poll() is not None:raise RuntimeError('Early exit')
            if (proc/'wchan').read_text().strip() in ('pipe_read','anon_pipe_read'):
                break
            time.sleep(.002)
        else:raise RuntimeError('Could not confirm blocked pipe read')
        m={l.split(':',1)[0]:int(l.split()[1]) for l in (proc/'smaps_rollup').read_text().splitlines() if l.startswith(('Rss:','Pss:'))}
        stdout,stderr=p.communicate(input=b'a b\n',timeout=3)
        assert (p.returncode,stdout,stderr)==(0,b'4 1 2\n',b'')
        return m['Rss'],m['Pss']
    finally:
        if p.poll() is None:p.kill();p.communicate()
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        c=tmp/'stats'
        sp.run(['cc','-O2','-s',root.parent/'r20/baseline.c','-o',c],check=True)
        builds={'R20-B':root.parent/'r20b/stats','R20-C1':root/'stats','C':c}
        orders=list(itertools.permutations(builds))*2
        with (out/'environment.txt').open('x') as f:
            for cmd in (['uname','-srmo'],['getconf','GNU_LIBC_VERSION'],['cc','--version']):
                print(sp.check_output(cmd,text=True).splitlines()[0],file=f)
            print('Available logical CPUs:',len(os.sched_getaffinity(0)),file=f)
            print('No CPU pinning or cache flush. C compiler for baseline only.',file=f)
            print('Library totals exclude dynamic interpreter and virtual DSO.',file=f)
            for build,exe in builds.items():
                print(build,exe.stat().st_size,'bytes; sha256',hashlib.sha256(exe.read_bytes()).hexdigest(),file=f)
                print('NEEDED, resolved files, summation of unique file sizes:',dependencies(exe),file=f)
        with (out/'samples.csv').open('x') as f,(out/'fixtures.csv').open('x') as fx:
            w=csv.writer(f,lineterminator='\n');w.writerow(['fixture','round','position','build','wall_ns','cpu_seconds'])
            fw=csv.writer(fx,lineterminator='\n');fw.writerow(['fixture','bytes','sha256','expected'])
            for name,data in fixtures().items():
                path=tmp/'input';path.write_bytes(data);expected=mod.oracle(data)[1]
                fw.writerow([name,len(data),hashlib.sha256(data).hexdigest(),expected.decode().strip()])
                for i,order in enumerate(orders):
                    for pos,build in enumerate(order):
                        with path.open('rb') as fd:
                            c0=cpu();t=time.monotonic_ns()
                            p=sp.run([builds[build]],stdin=fd,capture_output=True,timeout=10)
                            elapsed=time.monotonic_ns()-t;used=cpu()-c0
                        assert (p.returncode,p.stdout,p.stderr)==(0,expected,b''),(name,build,p)
                        w.writerow([name,i,pos,build,elapsed,f'{used:.9f}'])
                print(name,'36 verified launches',flush=True)
        with (out/'memory.csv').open('x') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['round','position','build','rss_kib','pss_kib'])
            for i,order in enumerate(itertools.permutations(builds)):
                for pos,build in enumerate(order):
                    w.writerow([i,pos,build,*blocked_memory(builds[build])])
            print('18 verified blocked-read memory observations',flush=True)
if __name__=='__main__':main(Path(sys.argv[1]))
