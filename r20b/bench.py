"""External matched triples. Compiler used for the conventional baseline only."""
import csv,resource,random,subprocess as sp,sys,tempfile,time,hashlib,itertools,os
from pathlib import Path
root=Path(__file__).resolve().parent
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location("r20_oracle",root.parent/"r20/test.py")
mod=module_from_spec(spec);spec.loader.exec_module(mod)
oracle=mod.oracle
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for app in ('crc','stats'):
            args=['cc','-O2','-s']
            if app=='crc':args+=['-DCRC']
            sp.run(args+[root.parent/'r20/baseline.c','-o',tmp/app],check=True)
        data=random.Random(2042).randbytes(8*1024*1024)
        (tmp/'input').write_bytes(data)
        (tmp/'empty').write_bytes(b'')
        expected=dict(zip(('crc','stats'),oracle(data)))
        empty=dict(zip(('crc','stats'),oracle(b'')))
        builds={'r20a':root.parent/'r20','r20b':root,'C':tmp}
        orders=list(itertools.permutations(builds))*2
        with (out/'samples.csv').open('x') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['app','input','round','build','wall_ns','cpu_seconds'])
            for app in ('crc','stats'):
                for kind,path,answer in [('empty',tmp/'empty',empty),('8MiB',tmp/'input',expected)]:
                    for i,order in enumerate(orders):
                        for build in order:
                            exe=builds[build]/app
                            with path.open('rb') as fd:
                                c=cpu();start=time.monotonic_ns()
                                p=sp.run([exe],stdin=fd,capture_output=True,timeout=10)
                                wall=time.monotonic_ns()-start;used=cpu()-c
                            assert p.returncode==0 and p.stdout==answer[app] and not p.stderr
                            w.writerow([app,kind,i,build,wall,f'{used:.9f}'])
        with (out/'environment.txt').open('x') as f:
            print('8 MiB fixture sha256',hashlib.sha256(data).hexdigest(),file=f)
            print('Affinity',sorted(os.sched_getaffinity(0)),file=f)
            for args in [['uname','-srmo'],['cc','--version'],['getconf','GNU_LIBC_VERSION']]:
                print(sp.check_output(args,text=True).splitlines()[0],file=f)
            for app in ('crc','stats'):
                for build,path in builds.items():
                    exe=path/app
                    print(app,build,exe.stat().st_size,'bytes',file=f)
                    dynamic=sp.check_output(['readelf','-d',exe],text=True)
                    print('\n'.join(l.strip() for l in dynamic.splitlines() if 'NEEDED' in l),file=f)
                    deps=sp.check_output(['ldd',exe],text=True)
                    paths={Path(l.split('=>')[1].strip().split()[0]).resolve() for l in deps.splitlines() if '=>' in l and l.split('=>')[1].strip().startswith('/')}
                    print('Resolved shared-library files',len(paths),'on-disk bytes',sum(p.stat().st_size for p in paths),file=f)
if __name__=='__main__':main(Path(sys.argv[1]))
