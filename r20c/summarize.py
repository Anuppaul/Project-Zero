"""Summarize raw observed data without discarding any successful run."""
import csv, statistics as s, sys
from pathlib import Path
d=Path(sys.argv[1]);mode=sys.argv[2]
def rows(name):return list(csv.DictReader((d/name).open()))
w=csv.writer(sys.stdout,lineterminator='\n')
if mode=='memory':
    rr=rows('memory.csv')
    w.writerow(['build','n','median_rss_kib','median_pss_kib','min_rss_kib','max_rss_kib','min_pss_kib','max_pss_kib'])
    for b in dict.fromkeys(r['build'] for r in rr):
        xs=[r for r in rr if r['build']==b]
        rss=[int(r['rss_kib']) for r in xs];pss=[int(r['pss_kib']) for r in xs]
        w.writerow([b,len(xs),s.median(rss),s.median(pss),min(rss),max(rss),min(pss),max(pss)])
else:
    rr=rows('samples.csv' if mode=='process' else 'component.csv')
    w.writerow(['fixture','build','n','median_wall_ms','median_cpu_ms','min_wall_ms','max_wall_ms'])
    for f in dict.fromkeys(r['fixture'] for r in rr):
        for b in dict.fromkeys(r['build'] for r in rr if r['fixture']==f):
            xs=[r for r in rr if r['fixture']==f and r['build']==b]
            wall=[int(r['wall_ns'])/1e6 for r in xs]
            cpu=[float(r['cpu_seconds'])*1000 if mode=='process' else int(r['process_cpu_ns'])/1e6 for r in xs]
            w.writerow([f,b,len(xs),*[f'{v:.4f}' for v in (s.median(wall),s.median(cpu),min(wall),max(wall))]])
