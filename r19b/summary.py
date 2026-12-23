"""Recompute production CPU and diagnostic latency independently."""
import csv,sys
from statistics import median
from pathlib import Path
root=Path(__file__).resolve().parent
def read(name):
    return list(csv.DictReader((root/name).open()))
prod=read('production/windows.csv')
diag=read('run/summary.csv')
assert len(prod)==len(diag)==8
for b in ['r18','r19b']:
    for i in (0,1):
        data=[list(map(int,row)) for row in csv.reader((root/f'run/{i}-{b}.csv').open())]
        ts=[t for k,t,*_ in data if k==1]
        assert len(ts)>=8 and all(800000<y-x<1250000 for x,y in zip(ts,ts[1:]))
        print(b,i,'sample median ms',round(median([y-x for x,y in zip(ts,ts[1:])])/1000,3))
    for delay in ('40','320'):
        def select(data):
            rows=[r for r in data if (r['build'],r['delay'])==(b,delay)]
            assert [r['round'] for r in rows]==['0','1']
            return rows
        cpus=[100*int(r['cpu_ns'])/int(r['wall_ns']) for r in select(prod)]
        print(b,delay,'CPU trials and median %',*(round(v,4) for v in [*cpus,median(cpus)]),'clear and nonempty ms',*(round(median(float(r[k]) for r in select(diag)),4) for k in ('clear_ms','nonempty_median_ms')))
