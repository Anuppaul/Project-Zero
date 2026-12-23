"""Matched embedded versus external fixture, identical wire and local framing."""
import pathlib,sys,csv,statistics,time,os,tempfile,subprocess as sp,random
from test import frame,expected,PKG
R=pathlib.Path(__file__).resolve().parent
MODES=('a','b','f');SIZES=(0,65536,1048576);GROUPS=15;BUILDS=('embedded','external')
def command(build,mode):
    return [R.parent/'r22h'/'exchange',mode] if build=='embedded' else [R/'exchange',PKG,mode]
def run(out):
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rows=[];rng=random.Random(2212)
    for repeat in (1,2):
        for n in SIZES:
            data=rng.randbytes(n);want=expected(data)
            with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as sink:
                src.write(frame(data))
                for mode in MODES:
                    for group in range(-1,GROUPS):
                        order=BUILDS if (group+repeat)%2 else BUILDS[::-1]
                        for build in order:
                            src.seek(0);sink.seek(0);sink.truncate()
                            before=time.perf_counter_ns();p=sp.Popen(command(build,mode),stdin=src,stdout=sink,stderr=sp.DEVNULL)
                            pid,status,ru=os.wait4(p.pid,0);wall=time.perf_counter_ns()-before
                            p.returncode=os.waitstatus_to_exitcode(status);assert pid==p.pid and p.returncode==0
                            sink.seek(0);assert sink.read()==want
                            if group>=0:rows.append((repeat,n,mode,group,build,wall,round((ru.ru_utime+ru.ru_stime)*1e9)))
    with open(out,'w') as f:
        w=csv.writer(f);w.writerow(('repeat','payload_bytes','mode','group','build','wall_ns','child_cpu_ns'));w.writerows(rows)
def summary(path):
    rows=list(csv.DictReader(open(path)))
    keys={(int(x['repeat']),int(x['payload_bytes']),x['mode'],int(x['group']),x['build']) for x in rows}
    assert len(rows)==len(keys) and keys=={(r,n,m,g,b) for r in (1,2) for n in SIZES for m in MODES for g in range(GROUPS) for b in BUILDS}
    assert all(int(x['wall_ns'])>0 and int(x['child_cpu_ns'])>=0 for x in rows)
    print('repeat,payload_bytes,mode,build,median_wall_ns,median_child_cpu_ns,groups')
    for r in (1,2):
        for n in SIZES:
            for m in MODES:
                for b in BUILDS:
                    xs=[x for x in rows if (int(x['repeat']),int(x['payload_bytes']),x['mode'],x['build'])==(r,n,m,b)]
                    print(r,n,m,b,statistics.median(int(x['wall_ns']) for x in xs),statistics.median(int(x['child_cpu_ns']) for x in xs),len(xs),sep=',')
if __name__=='__main__':
    if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
    else:out=pathlib.Path(sys.argv[1]);run(out);summary(out)
