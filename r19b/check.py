import sys,csv
from pathlib import Path
from statistics import median
out=Path(sys.argv[1])
rows=list(csv.DictReader((out/'windows.csv').open()))
assert len(rows)==8
wr=csv.writer(sys.stdout,lineterminator='\n')
wr.writerow('round build delay changes passes filter_total_ms sample_median_ms clear_ms nonempty_median_ms final_median_ms match miss clear raw probe_cpu_pct'.split())
for i in range(2):
    for rev in ['r18','r19b']:
        events=[tuple(map(int,r)) for r in csv.reader((out/f'{i}-{rev}.csv').open())]
        keys=[j for j,r in enumerate(events) if r[0]==5]
        assert len(keys)==32,(rev,i,len(keys))
        for n,delay in enumerate(([40,320] if i==0 else [320,40])):
            row,=[r for r in rows if (int(r['round']),r['build'],int(r['delay']))==(i,rev,delay)]
            assert int(row['cycles'])>0
            part=events[keys[16*n]:keys[16] if not n else None]
            times=[]; samples=[]; final=[]; counts=[]; change=0
            for j,(k,t,raw,vis) in enumerate(part):
                if k==5:
                    change+=1
                    last=t
                if k in (1,2):
                    assert part[j-1][0]==(7 if k==1 else 6)
                    (samples if k==1 else times).append((t-part[j-1][1])/1000)
                    if k==2 and change in (7,15,16):
                        final.append((t-last)/1000)
                        counts.append((vis,raw))
            assert len(counts)==3 and counts[0][0] in (8,9) and counts[1][0]==0 and counts[2][0]==counts[2][1]>=256,counts
            assert len(samples)>=2
            wr.writerow([i,rev,delay,change,len(times),round(sum(times),3),round(median(samples),3),final[-1],round(median(final[:-1]),3),round(median(final),3),*[x[0] for x in counts],counts[-1][1],round(100*int(row['cpu_ns'])/int(row['wall_ns']),3)])
