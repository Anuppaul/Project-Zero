import csv,sys,itertools
from statistics import median
from pathlib import Path
rows=list(csv.DictReader(Path(sys.argv[1]).open()))
assert len(rows)==144
builds=['r20a','r20b','C']
orders=list(itertools.permutations(builds))*2
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow(['app','input','build','median_wall_ms','median_cpu_ms','min_wall_ms','max_wall_ms'])
for app in ('crc','stats'):
    for kind in ('empty','8MiB'):
        for i,order in enumerate(orders):
            assert [r['build'] for r in rows if (r['app'],r['input'],r['round'])==(app,kind,str(i))]==list(order)
        for b in builds:
            part=[r for r in rows if (r['app'],r['input'],r['build'])==(app,kind,b)]
            wall=[int(r['wall_ns'])/1e6 for r in part]
            cpu=[float(r['cpu_seconds'])*1000 for r in part]
            assert min(wall)>0 and min(cpu)>=0
            w.writerow([app,kind,b,*[round(n,4) for n in (median(wall),median(cpu),min(wall),max(wall))]])
