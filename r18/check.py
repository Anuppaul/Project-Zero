"""Validate paired windows and replay raw native GTK event records."""
import csv,sys
from statistics import median
from pathlib import Path
out=Path(sys.argv[1])
rows=list(csv.DictReader((out/'paired.csv').open()))
assert len(rows)==16
for i in range(4):
    order=['r16','r18'] if i%2==0 else ['r18','r16']
    assert [(r['pair'],r['build'],r['phase']) for r in rows[4*i:4*i+4]]==[(str(i),b,p) for b in order for p in ['churn','typing']]
for r in rows:
    assert int(r['wall_ns'])>7e9 and int(r['rss_kib'])>=int(r['pss_kib'])>0
    assert abs(float(r['cpu_pct'])-100*int(r['cpu_ns'])/int(r['wall_ns']))<1e-8
def trace(file):
    events=[tuple(map(int,r)) for r in csv.reader(file.open())]
    assert all(a[1]<=b[1] for a,b in zip(events,events[1:]))
    pause,=[t for k,t,*_ in events if k==3]
    resume,=[t for k,t,*_ in events if k==4]
    assert resume>pause and not any(k==1 and pause<t<resume for k,t,*_ in events)
    intervals=[]
    for test in (lambda t:t<pause,lambda t:t>resume):
        samples=[t for k,t,*_ in events if k==1 and test(t)]
        delta=[(b-a)/1000 for a,b in zip(samples,samples[1:])]
        assert len(delta)>=3 and 850<median(delta)<1250
        intervals.append(median(delta))
    changes=filters=0
    groups=[]
    last=None
    for k,t,raw,visible in events:
        if k==5:
            if last is None or t-last>300000:
                groups.append([])
            last=t
            changes+=int(t<pause)
        elif k==2 and last is not None:
            groups[-1].append((t,raw,visible,(t-last)/1000))
            filters+=int(t<pause)
    assert len(groups)==10 and all(groups),file
    settled=[group[-1] for group in groups]
    assert [r[2] for r in settled]==[8,1,0,8,1,0,8,256,0,settled[-1][1]],settled
    assert len({r[1] for r in settled[-4:]})==1 and all(pause<r[0]<resume for r in settled[-4:])
    latency=[r[3] for r in settled]
    assert median(latency)<200
    return [changes,filters,median(latency),max(latency),*intervals]
for b in ('r16','r18'):
    for p in ('churn','typing'):
        part=[r for r in rows if r['build']==b and r['phase']==p]
        print(b,p,'median CPU %, RSS MiB, PSS MiB, visible ms',
              *(round(median(float(r[k]) for r in part)/s,4) for k,s in [('cpu_pct',1),('rss_kib',1024),('pss_kib',1024),('visible_ms',1)]))
    for i in range(2):
        print(b,i,'changes, refilters, final latency median/max ms, active/resumed median ms',*trace(out/f'trace-{i}-{b}.csv'))
print('PASS: 8 production launches, 4 event traces, 40 settled query checks')
