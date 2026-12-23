"""Matched lifecycle transactions; local filesystem fsync included."""
import pathlib,sys,os,tempfile,csv,statistics,subprocess as sp,time
from test import R,VERSIONS,RAW
BUILDS=('native','python');OPS=('i','u','r');GROUPS=15
def command(build,d,op,source):
    args=[d,op,source]
    return [R/'lifecycle',*args] if build=='native' else [sys.executable,R/'baseline.py',*args]
def prepare(d,op):
    if op!='i':
        with open(d/'active.pkg','wb') as f:f.write(RAW[int(op=='r')]);f.flush();os.fsync(f.fileno())
    fd=os.open(d,os.O_DIRECTORY|os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def run(out):
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rows=[]
    for repeat in (1,2):
        for op in OPS:
            minor=int(op=='u')
            for group in range(-1,GROUPS):
                order=BUILDS if (group+repeat)%2 else BUILDS[::-1]
                with tempfile.TemporaryDirectory() as tmp:
                    dirs={b:pathlib.Path(tmp)/b for b in BUILDS}
                    for d in dirs.values():d.mkdir();prepare(d,op)
                    for b in order:
                        d=dirs[b];before=time.perf_counter_ns()
                        p=sp.Popen(command(b,d,op,VERSIONS[minor]),stdout=sp.DEVNULL,stderr=sp.DEVNULL)
                        pid,status,ru=os.wait4(p.pid,0);wall=time.perf_counter_ns()-before
                        p.returncode=os.waitstatus_to_exitcode(status);assert pid==p.pid and p.returncode==0,(b,op,p.returncode)
                        assert (d/'active.pkg').read_bytes()==RAW[minor] and not (d/'stage.pkg').exists()
                        if group>=0:rows.append((repeat,op,group,b,wall,round((ru.ru_utime+ru.ru_stime)*1e9)))
    with open(out,'w') as f:
        w=csv.writer(f);w.writerow(('repeat','operation','group','build','wall_ns','child_cpu_ns'));w.writerows(rows)
def summary(path):
    rows=list(csv.DictReader(open(path)));keys={(int(x['repeat']),x['operation'],int(x['group']),x['build']) for x in rows}
    assert len(rows)==len(keys) and keys=={(r,o,g,b) for r in (1,2) for o in OPS for g in range(GROUPS) for b in BUILDS}
    assert all(int(x['wall_ns'])>0 and int(x['child_cpu_ns'])>=0 for x in rows)
    print('repeat,operation,build,median_wall_ns,median_child_cpu_ns,groups')
    for r in (1,2):
        for op in OPS:
            for b in BUILDS:
                xs=[x for x in rows if (int(x['repeat']),x['operation'],x['build'])==(r,op,b)]
                print(r,op,b,statistics.median(int(x['wall_ns']) for x in xs),statistics.median(int(x['child_cpu_ns']) for x in xs),len(xs),sep=',')
if __name__=='__main__':
    if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
    else:out=pathlib.Path(sys.argv[1]);run(out);summary(out)
