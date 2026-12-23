"""Matched launches, compiler only for independently written C app baseline."""
import csv,hashlib,os,random,resource,statistics,subprocess as sp,sys,tempfile,time
from pathlib import Path
from test import encode
root=Path(__file__).resolve().parent
def cpu():
    x=resource.getrusage(resource.RUSAGE_CHILDREN)
    return x.ru_utime+x.ru_stime
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);builds={}
        for i,app in enumerate(('pack','unpack','verify')):
            c=tmp/app
            sp.run(['cc','-O3','-march=native','-s',f'-DMODE={i}',root/'baseline.c','-o',c],check=True)
            builds[app]={'Native':root/app,'C':c}
        with (out/'environment.txt').open('x') as f:
            for cmd in (['uname','-srmo'],['getconf','GNU_LIBC_VERSION'],['cc','--version']):
                print(sp.check_output(cmd,text=True).splitlines()[0],file=f)
            print('CPU affinity count:',len(os.sched_getaffinity(0)),'; no pinning, warm page cache',file=f)
            for app,bs in builds.items():
                for name,exe in bs.items():
                    needed=[line.strip() for line in sp.check_output(['readelf','-d',exe],text=True).splitlines() if '(NEEDED)' in line]
                    print(app,name,exe.stat().st_size,'bytes',hashlib.sha256(exe.read_bytes()).hexdigest(),needed,file=f)
        n=8*1024*1024
        fixtures={'empty':b'','random8':random.Random(2110).randbytes(n),'text8':(b'Project Zero binary record test.\n'*((n//32)+2))[:n]}
        with (out/'samples.csv').open('x') as f,(out/'fixtures.csv').open('x') as ff:
            w=csv.writer(f,lineterminator='\n');w.writerow(['app','fixture','round','position','build','wall_ns','cpu_seconds'])
            fw=csv.writer(ff,lineterminator='\n');fw.writerow(['fixture','raw_bytes','encoded_bytes','raw_sha256','encoded_sha256'])
            rawpath=tmp/'raw';encodedpath=tmp/'encoded';output=tmp/'output'
            for label,data in fixtures.items():
                encoded=encode(data);rawpath.write_bytes(data);encodedpath.write_bytes(encoded)
                fw.writerow([label,len(data),len(encoded),hashlib.sha256(data).hexdigest(),hashlib.sha256(encoded).hexdigest()])
                for app,bs in builds.items():
                    source=rawpath if app=='pack' else encodedpath
                    expected=encoded if app=='pack' else data if app=='unpack' else b''
                    for i in range(24):
                        order=list(bs) if i%2==0 else list(bs)[::-1]
                        for pos,name in enumerate(order):
                            with source.open('rb') as inp,output.open('wb') as dest:
                                c=cpu();t=time.monotonic_ns()
                                p=sp.run([bs[name]],stdin=inp,stdout=dest,stderr=sp.PIPE,timeout=10)
                                elapsed=time.monotonic_ns()-t;used=cpu()-c
                            assert (p.returncode,p.stderr)==(0,b'') and output.read_bytes()==expected,(app,label,name,p)
                            w.writerow([app,label,i,pos,name,elapsed,f'{used:.9f}'])
                    print(app,label,48,'validated launches',flush=True)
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
