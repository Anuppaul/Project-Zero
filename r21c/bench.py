"""Matched actual native/C launches, same fixtures, alternating order."""
import csv,hashlib,os,resource,statistics,subprocess as sp,sys,tempfile,time
from pathlib import Path
from test import ROOT,rec,image,query,LATEST,CURRENT,PENDING
APPS=('commit','get','check','recover','snapshot')
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return r.ru_utime+r.ru_stime
def main(out):
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        t=Path(td);stores={k:t/k for k in ('Native','C')}
        for p in stores.values():p.mkdir()
        builds={}
        for i,app in enumerate(APPS):
            exe=t/app;sp.run(['cc','-O3','-march=native','-s',f'-DMODE={i}',ROOT/'baseline.c','-o',exe],check=True)
            builds[app]={'Native':ROOT/app,'C':exe}
        with (out/'environment.txt').open('x') as f:
            for cmd in (['uname','-srmo'],['getconf','GNU_LIBC_VERSION'],['cc','--version'],['stat','-f','-c','%T',str(t)]):
                print(sp.check_output(cmd,text=True).splitlines()[0],file=f)
            print('CPU affinity count:',len(os.sched_getaffinity(0)),'; warm cache, real fsync in virtual host',file=f)
            for app,bs in builds.items():
                for name,exe in bs.items():print(app,name,exe.stat().st_size,hashlib.sha256(exe.read_bytes()).hexdigest(),file=f)
        with (out/'samples.csv').open('x') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['app','generations','round','position','build','wall_ns','cpu_seconds'])
            for count in (1,32,255):
                records=[rec(i,{k:bytes([i%256])*240 for k in range(1,16)}) for i in range(1,count+2)]
                old=image(records[:-1]);new=image(records);delta=records[-1]
                for app,bs in builds.items():
                    for i in range(24):
                        order=list(bs) if i%2==0 else list(bs)[::-1]
                        for pos,name in enumerate(order):
                            d=stores[name];p=d/CURRENT;p.write_bytes(old)
                            # Fixture preparation outside measurement, flush old snapshot & directory.
                            with p.open('rb') as fi:os.fsync(fi.fileno())
                            fd=os.open(d,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
                            data=delta if app=='commit' else query(1,15) if app=='get' else b''
                            expected=b'\x01'*240 if app=='get' else old if app=='snapshot' else b''
                            c=cpu();ts=time.monotonic_ns();r=sp.run([bs[name],d],input=data,capture_output=True,timeout=10);wall=time.monotonic_ns()-ts;used=cpu()-c
                            assert (r.returncode,r.stdout,r.stderr)==(0,expected,b''),(app,name,r.returncode)
                            assert p.read_bytes()==(new if app=='commit' else old) and not (d/PENDING).exists()
                            w.writerow([app,count,i,pos,name,wall,f'{used:.9f}'])
                    print(app,count,48,'validated launches',flush=True)
def summary(out):
    rows=list(csv.DictReader((out/'samples.csv').open()));w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['app','generations','native_median_wall_ms','C_median_wall_ms','C_over_native','native_median_cpu_ms','C_median_cpu_ms','n_per_build'])
    for app,g in dict.fromkeys((r['app'],r['generations']) for r in rows):
        n,c=([r for r in rows if r['app']==app and r['generations']==g and r['build']==b] for b in ('Native','C'))
        a,b=(statistics.median(int(r['wall_ns'])/1e6 for r in rs) for rs in (n,c))
        ac,bc=(statistics.median(float(r['cpu_seconds'])*1000 for r in rs) for rs in (n,c))
        w.writerow([app,g,f'{a:.4f}',f'{b:.4f}',f'{b/a:.3f}',f'{ac:.4f}',f'{bc:.4f}',len(n)])
if __name__=='__main__':
    out=Path(sys.argv[1]);summary(out) if len(sys.argv)>2 else main(out)
