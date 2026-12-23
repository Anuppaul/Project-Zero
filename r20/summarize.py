import csv,sys
from statistics import median
from pathlib import Path
rows=list(csv.DictReader(Path(sys.argv[1]).open()))
assert len(rows)==96
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow(['app','input','build','median_wall_ms','median_cpu_ms','min_wall_ms','max_wall_ms'])
for app in ('crc','stats'):
    for kind in ('empty','8MiB'):
        for i in range(12):
            assert [r['build'] for r in rows if (r['app'],r['input'],r['pair'])==(app,kind,str(i))]==(['native','C'] if i%2==0 else ['C','native'])
        for b in ('native','C'):
            part=[r for r in rows if (r['app'],r['input'],r['build'])==(app,kind,b)]
            wall=[int(r['wall_ns'])/1e6 for r in part]
            cpu=[float(r['cpu_seconds'])*1000 for r in part]
            assert min(wall)>0 and min(cpu)>=0
            w.writerow([app,kind,b,*[round(n,4) for n in (median(wall),median(cpu),min(wall),max(wall))]])
