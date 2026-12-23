"""Fair matched app launch benchmark. C only is compiled."""
import csv,hashlib,os,random,resource,statistics,subprocess as sp,sys,tempfile,time
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'r21'))
from test import encode
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        tmp=Path(td);builds={}
        # Storage temporary directories on the same filesystem as the benchmark input.
        stores={name:tmp/name for name in ('Native','C')}
        for p in stores.values():p.mkdir()
        for i,app in enumerate(('commit','get','check','recover')):
            c=tmp/app
            sp.run(['cc','-O3','-march=native','-s',f'-DMODE={i}',root/'baseline.c','-o',c],check=True)
            builds[app]={'Native':root/app,'C':c}
        with (out/'environment.txt').open('x') as f:
            for cmd in (['uname','-srmo'],['getconf','GNU_LIBC_VERSION'],['cc','--version'],['stat','-f','-c','%T',str(tmp)]):
                print(sp.check_output(cmd,text=True).splitlines()[0],file=f)
            print('CPU affinity count:',len(os.sched_getaffinity(0)),'; no pinning, warm cache, real fsync (virtual filesystem)',file=f)
            for app,bs in builds.items():
                for name,exe in bs.items():
                    needed=[line.strip() for line in sp.check_output(['readelf','-d',exe],text=True).splitlines() if '(NEEDED)' in line]
                    print(app,name,exe.stat().st_size,'bytes',hashlib.sha256(exe.read_bytes()).hexdigest(),needed,file=f)
        n=8*1024*1024
        fixtures={'empty':b'','small4k':random.Random(12).randbytes(4096),'random8':random.Random(2120).randbytes(n),'text8':(b'Project Zero binary durable record.\n'*((n//32)+2))[:n]}
        with (out/'samples.csv').open('x') as f,(out/'fixtures.csv').open('x') as ff:
            w=csv.writer(f,lineterminator='\n');w.writerow(['app','fixture','round','position','build','wall_ns','cpu_seconds'])
            fw=csv.writer(ff,lineterminator='\n');fw.writerow(['fixture','raw_bytes','encoded_bytes','raw_sha256','encoded_sha256'])
            src=tmp/'input';output=tmp/'output'
            for label,data in fixtures.items():
                encoded=encode(data);src.write_bytes(data)
                fw.writerow([label,len(data),len(encoded),hashlib.sha256(data).hexdigest(),hashlib.sha256(encoded).hexdigest()])
                for name,store in stores.items():
                    with src.open('rb') as inp:
                        p=sp.run([builds['commit'][name],store],stdin=inp,capture_output=True,timeout=15)
                    assert p.returncode==0 and (store/'current.pzrf').read_bytes()==encoded
                for app,bs in builds.items():
                    for i in range(16):
                        order=list(bs) if i%2==0 else list(bs)[::-1]
                        for pos,name in enumerate(order):
                            store=stores[name]
                            with src.open('rb') as inp,output.open('wb') as dest:
                                c=cpu();t=time.monotonic_ns()
                                p=sp.run([bs[name],store],stdin=inp,stdout=dest,stderr=sp.PIPE,timeout=15)
                                elapsed=time.monotonic_ns()-t;used=cpu()-c
                            expected=data if app=='get' else b''
                            assert (p.returncode,p.stderr)==(0,b'') and output.read_bytes()==expected,(app,label,name,p)
                            assert not (store/'.pz-pending').exists() and (store/'current.pzrf').read_bytes()==encoded
                            w.writerow([app,label,i,pos,name,elapsed,f'{used:.9f}'])
                    print(app,label,32,'validated launches',flush=True)
def summarize(out):
    rows=list(csv.DictReader((out/'samples.csv').open()))
    w=csv.writer(sys.stdout,lineterminator='\n');w.writerow(['app','fixture','build','n','median_wall_ms','median_cpu_ms','min_wall_ms','max_wall_ms'])
    for key in dict.fromkeys((r['app'],r['fixture'],r['build']) for r in rows):
        rs=[r for r in rows if (r['app'],r['fixture'],r['build'])==key]
        t=[int(r['wall_ns'])/1e6 for r in rs];c=[float(r['cpu_seconds'])*1000 for r in rs]
        w.writerow([*key,len(rs),*[f'{v:.4f}' for v in (statistics.median(t),statistics.median(c),min(t),max(t))]])
if __name__=='__main__':
    out=Path(sys.argv[1])
    if len(sys.argv)>2 and sys.argv[2]=='summary':summarize(out)
    else:main(out)
