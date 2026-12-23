"""Same R21-C fixtures and durability. Four-way balanced launch order.
Only the C baselines are compiled, including matching static glibc C."""
import csv,gzip,hashlib,os,resource,statistics,subprocess as sp,sys,tempfile,time
from pathlib import Path
from layout import ROOT,APPS
sys.path.insert(0,str(ROOT.parent/'r21c'))
from test import rec,image,query,CURRENT,PENDING
NAMES=('R21-C','Native-static','C-dynamic','C-static')
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return r.ru_utime+r.ru_stime
def main(out,rounds):
    assert rounds>=8 and rounds%8==0
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        t=Path(td);stores={k:t/k for k in NAMES}
        for p in stores.values():p.mkdir()
        builds={}
        for i,app in enumerate(APPS):
            builds[app]={'R21-C':ROOT.parent/'r21c'/app,'Native-static':ROOT/app}
            for label,extra in [('C-dynamic',[]),('C-static',['-static'])]:
                p=t/f'{app}-{label}';sp.run(['cc','-O3','-march=native','-s',*extra,f'-DMODE={i}',ROOT.parent/'r21c'/'baseline.c','-o',p],check=True)
                builds[app][label]=p
        # Standardized single CPU affinity inherited by all measured subprocesses.
        affinity=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(affinity)})
        with (out/'environment.txt').open('x') as f:
            for cmd in (['uname','-srmo'],['getconf','GNU_LIBC_VERSION'],['cc','--version'],['stat','-f','-c','%T',str(t)]):
                print(sp.check_output(cmd,text=True).splitlines()[0],file=f)
            print(f'Pinned one logical CPU from {len(affinity)} allowed; warm cache, real fsync; {rounds} rounds/cell',file=f)
            for app,bs in builds.items():
                for label,p in bs.items():print(app,label,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),file=f)
        with (out/'samples.csv').open('x') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['app','generations','round','position','build','wall_ns','cpu_seconds'])
            for count in (1,32,255):
                records=[rec(i,{k:bytes([i%256])*240 for k in range(1,16)}) for i in range(1,count+2)]
                old=image(records[:-1]);new=image(records);delta=records[-1]
                for app,bs in builds.items():
                    for i in range(rounds):
                        k=i%4;order=NAMES[k:]+NAMES[:k]
                        if (i//4)%2:order=order[::-1]
                        for pos,label in enumerate(order):
                            d=stores[label];p=d/CURRENT;p.write_bytes(old)
                            with p.open('rb') as fi:os.fsync(fi.fileno())
                            fd=os.open(d,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
                            data=delta if app=='commit' else query(1,15) if app=='get' else b''
                            expected=b'\x01'*240 if app=='get' else old if app=='snapshot' else b''
                            c=cpu();ts=time.monotonic_ns();r=sp.run([bs[label],d],input=data,capture_output=True,timeout=10);wall=time.monotonic_ns()-ts;used=cpu()-c
                            assert (r.returncode,r.stdout,r.stderr)==(0,expected,b''),(app,label,r.returncode)
                            assert p.read_bytes()==(new if app=='commit' else old) and not (d/PENDING).exists()
                            w.writerow([app,count,i,pos,label,wall,f'{used:.9f}'])
                    print(app,count,rounds*4,'validated launches',flush=True)
def summary(out):
    raw=out/'samples.csv'; stream=raw.open() if raw.exists() else gzip.open(out/'samples.csv.gz','rt')
    with stream:rows=list(csv.DictReader(stream))
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['app','generations','old_native_ms','new_native_ms','C_dynamic_ms','C_static_ms','old_over_new','dynamic_over_new','static_over_new','old_native_cpu_ms','new_native_cpu_ms','C_dynamic_cpu_ms','C_static_cpu_ms','n_per_build'])
    for app,g in dict.fromkeys((r['app'],r['generations']) for r in rows):
        groups=[[r for r in rows if r['app']==app and r['generations']==g and r['build']==n] for n in NAMES]
        assert len(set(map(len,groups)))==1
        times=[statistics.median(int(r['wall_ns'])/1e6 for r in rs) for rs in groups]
        cpus=[statistics.median(float(r['cpu_seconds'])*1000 for r in rs) for rs in groups]
        w.writerow([app,g,*[f'{x:.4f}' for x in times],*[f'{times[i]/times[1]:.3f}' for i in (0,2,3)],*[f'{x:.4f}' for x in cpus],len(groups[0])])
if __name__=='__main__':
    out=Path(sys.argv[1]);summary(out) if len(sys.argv)>2 and sys.argv[2]=='summary' else main(out,int(sys.argv[2]) if len(sys.argv)>2 else 48)
