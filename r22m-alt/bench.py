"""External paired tmpfs benchmark; no code generation."""
from pathlib import Path
import csv, os, random, signal, statistics as st, subprocess as sp, tempfile, time
from test import R,P,packages,put,current,ENV,fixture,stopped,kill
OUT=R/'run'
def timed(exe,fd,op,source,want=0):
    args=[str(exe),str(fd),op,source]
    os.set_inheritable(fd,True)
    try:
        t=time.perf_counter_ns()
        pid=os.posix_spawn(str(exe),args,ENV)
        _,status,usage=os.wait4(pid,0)
        ms=(time.perf_counter_ns()-t)/1e6
    finally:os.set_inheritable(fd,False)
    assert os.waitstatus_to_exitcode(status)==want,(args,status)
    return ms,(usage.ru_utime+usage.ru_stime)*1000,usage.ru_maxrss

def bench():
    rows=[];rng=random.Random(22013)
    for rep in (1,2):
        for cycle in range(15):
            with fixture() as (kroot,kfd),fixture() as (mroot,mfd):
                for i,p in enumerate(packages):put(kroot/f'v{i}',p)
                for op,minor in [('i',0),('u',1),('r',0)]:
                    items=[('K',R.parent/'r22k'/'lifecycle',kroot,kfd),('M',R/'lifecycle',mroot,mfd)]
                    rng.shuffle(items)
                    for order,(variant,exe,root,fd) in enumerate(items):
                        wall,cpu,rss=timed(exe,fd,op,f'v{minor}')
                        assert current(root)==packages[minor]
                        rows.append([rep,cycle,op,order,variant,wall,cpu,rss])
    with (OUT/'transactions.csv').open('w') as f:
        csv.writer(f).writerows([['repeat','cycle','operation','order','variant','wall_ms','cpu_ms','wait4_maxrss_kib'],*rows])
    summary=[]
    for rep in (1,2):
        for op in 'iur':
            for variant in 'KM':
                cell=[r[5:] for r in rows if r[0]==rep and r[2]==op and r[4]==variant]
                summary.append([rep,op,variant,len(cell),*[round(st.median(c),6) for c in zip(*cell)]])
    with (OUT/'summary.csv').open('w') as f:
        csv.writer(f).writerows([['repeat','operation','variant','n','wall_median_ms','cpu_median_ms','wait4_maxrss_median_kib'],*summary])
    print(len(rows),'actual launches, exact active state every launch, 90 matched pairs')

def startup():
    # Launch to deliberately invalid operation exit, includes loader/init, not app readiness.
    rows=[];rng=random.Random(22014)
    for rep in (1,2):
        with fixture(0) as (root,fd):
            for i in range(30):
                variants=[('K',R.parent/'r22k'/'lifecycle'),('M',R/'lifecycle')]
                rng.shuffle(variants)
                for order,(variant,exe) in enumerate(variants):
                    wall,cpu,rss=timed(exe,fd,'x','v1',1)
                    assert current(root)==packages[0]
                    rows.append([rep,i,order,variant,wall,cpu,rss])
    with (OUT/'startup.csv').open('w') as f:
        csv.writer(f).writerows([['repeat','trial','order','variant','wall_ms','cpu_ms','wait4_maxrss_kib'],*rows])
    for rep in (1,2):
        for variant in 'KM':
            cell=[r[4:] for r in rows if r[0]==rep and r[3]==variant]
            print('startup',rep,variant,*(round(st.median(c),6) for c in zip(*cell)))
    print(len(rows),'early argument rejection launches')

def memory():
    rows=[];maps=[]
    for variant in ('K','M'):
        for i in range(5):
            with fixture(0) as (root,fd):
                if variant=='K':
                    put(root/'v1',packages[1]);exe=R.parent/'r22k'/'lifecycle-before'
                else:exe=R/'lifecycle-before'
                c=sp.Popen([str(exe),str(fd),'u','v1'],pass_fds=(fd,),env=ENV)
                try:
                    import time
                    deadline=time.monotonic()+3
                    while True:
                        p,s=os.waitpid(c.pid,os.WNOHANG|os.WUNTRACED)
                        if p:break
                        assert time.monotonic()<deadline,'stop timeout'
                        time.sleep(.001)
                    if not os.WIFSTOPPED(s):
                        c.returncode=os.waitstatus_to_exitcode(s)
                        raise AssertionError((variant,s))
                    assert (root/'stage.pkg').read_bytes()==packages[1]
                    assert current(root)==packages[0]
                    proc=Path(f'/proc/{c.pid}')
                    roll={}
                    for line in (proc/'smaps_rollup').read_text().splitlines():
                        key,sep,value=line.partition(':')
                        if sep and key in ('Rss','Pss','Private_Clean','Private_Dirty','Anonymous'):
                            roll[key]=int(value.split()[0])
                    rows.append([variant,i]+[roll[k] for k in ('Rss','Pss','Private_Clean','Private_Dirty','Anonymous')])
                    totals={};perms={};paths={}
                    for line in (proc/'maps').read_text().splitlines():
                        cols=line.split(maxsplit=5)
                        if len(cols)!=6 or not cols[5].startswith('/'):continue
                        a,b=map(lambda x:int(x,16),cols[0].split('-'))
                        p=Path(cols[5])
                        name='ELF' if p==exe else p.name
                        totals[name]=totals.get(name,0)+(b-a)
                        perms.setdefault(name,[]).append(cols[1])
                        paths[name]=p
                    for name,size in totals.items():
                        maps.append([variant,i,name,paths[name].stat().st_size,size,' '.join(perms[name])])
                finally:
                    if c.poll() is None:c.kill();c.wait(timeout=3)
    with (OUT/'memory.csv').open('w') as f:
        csv.writer(f).writerows([['variant','trial','rss_kib','pss_kib','private_clean_kib','private_dirty_kib','anonymous_kib'],*rows])
    with (OUT/'mappings.csv').open('w') as f:
        csv.writer(f).writerows([['variant','trial','file','installed_bytes','mapped_bytes','permissions'],*maps])
    print('10 stopped-child smaps_rollup observations, before stage revalidation')
if __name__=='__main__':bench();startup();memory()
