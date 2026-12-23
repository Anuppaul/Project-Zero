#!/usr/bin/env python3
"""Matched process and memory benchmark; external conventional measurement."""
import csv, hashlib, pathlib, random, resource, statistics, subprocess, sys, time
from test import freeport,result
ROOT=pathlib.Path(__file__).resolve().parent
OUT=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'run'
OUT.mkdir(exist_ok=True,parents=True)
EXES={'native':(ROOT/'client',ROOT/'server'),'c':(ROOT/'run/c-client',ROOT/'run/c-server')}
if '--static' in sys.argv:
    EXES['c']=(ROOT/'run/c-static-client',ROOT/'run/c-static-server')
R=random.Random(2202)
fixtures={'empty':b'','64B':R.randbytes(64),'4096B_random':R.randbytes(4096),'4096B_text':(b'Project Zero binary first.\n'*200)[:4096]}
def usage():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return (r.ru_utime+r.ru_stime)*1000
def trial(build,data,memory=False):
    client,server=EXES[build]
    port=str(freeport())
    before=usage(); t=time.perf_counter_ns()
    s=subprocess.Popen([server,port],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        assert s.stdout.readline()==b'READY\n'
        start=(time.perf_counter_ns()-t)/1e6
        if memory:
            vals={}
            for line in pathlib.Path(f'/proc/{s.pid}/smaps_rollup').read_text().splitlines():
                if line.startswith(('Rss:','Pss:')):k,v,_=line.split();vals[k[:-1]]=int(v)
        t=time.perf_counter_ns()
        c=subprocess.run([client,port],input=data,capture_output=True,timeout=5)
        rtt=(time.perf_counter_ns()-t)/1e6
        c_cpu=usage()-before
        assert c.returncode==0 and c.stdout==result(data) and not c.stderr,c
        assert s.wait(timeout=5)==0 and s.stdout.read()==b'' and s.stderr.read()==b''
        s_cpu=usage()-before-c_cpu
        return (start,rtt,c_cpu,s_cpu,vals['Rss'],vals['Pss']) if memory else (start,rtt,c_cpu,s_cpu)
    finally:
        if s.poll() is None:s.kill();s.wait()
        s.stdout.close();s.stderr.close()
with (OUT/'fixtures.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['fixture','bytes','sha256'])
    for name,data in fixtures.items():w.writerow([name,len(data),hashlib.sha256(data).hexdigest()])
# warm-up verified, not sampled
for build in EXES:
    for data in fixtures.values():trial(build,data)
rows=[]
with (OUT/'samples.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['fixture','trial','build','order','startup_ms','roundtrip_ms','client_cpu_ms','server_cpu_ms'])
    for name,data in fixtures.items():
        for i in range(32):
            order=['native','c'] if i%2==0 else ['c','native']
            for k,build in enumerate(order):
                vals=trial(build,data);w.writerow([name,i,build,k,*[f'{v:.6f}' for v in vals]])
                rows.append((name,i,build,k,*vals))
with (OUT/'summary.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['fixture','build','n','startup_median_ms','startup_min_ms','startup_max_ms','rtt_median_ms','rtt_min_ms','rtt_max_ms','client_cpu_median_ms','server_cpu_median_ms','total_cpu_median_ms'])
    for name in fixtures:
        for build in EXES:
            r=[x[4:] for x in rows if x[0]==name and x[2]==build];cols=list(zip(*r))
            w.writerow([name,build,len(r),*[f'{v:.6f}' for v in (statistics.median(cols[0]),min(cols[0]),max(cols[0]),statistics.median(cols[1]),min(cols[1]),max(cols[1]),statistics.median(cols[2]),statistics.median(cols[3]),statistics.median(x[2]+x[3] for x in r))]])
with (OUT/'memory.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['trial','build','server_blocked_rss_kib','server_blocked_pss_kib'])
    for i in range(12):
        for build in (['native','c'] if i%2==0 else ['c','native']):
            *_,rss,pss=trial(build,fixtures['64B'],True);w.writerow([i,build,rss,pss])
print(f'{len(rows)} checked paired exchanges, {len(rows)*2} timed child launches, 24 extra blocked-server memory snapshots')
