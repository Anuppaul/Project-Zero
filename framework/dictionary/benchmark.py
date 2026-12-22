import csv,json,statistics,sys,time
from pathlib import Path
from zero import Dictionary,ROOT,bridge,check,compact,read,digest,learn,collect
import tiktoken
here=Path(__file__).resolve().parent
lock=json.loads((here/'sources.json').read_text())
doc=json.loads((here/'dictionary.json').read_text())
assert doc==learn(collect(lock))
d=Dictionary(doc)
enc=tiktoken.get_encoding('o200k_base')
report=csv.writer(sys.stdout,lineterminator='\n')
report.writerow(['file','split','bytes','references','literal_zero_tokens','dictionary_tokens','median_expand_ms','p95_expand_ms','sha256'])
paths=[ROOT/l['path'] for l in lock]+[ROOT/'pz3/pz3']+[Path(p) for p in sys.argv[1:]]
for i,path in enumerate(paths):
    raw=read(path)
    m=d.encode(raw)
    base=d.encode(raw,False)
    assert bridge.expand(base)==raw==bridge.expand(d.translate(m))
    assert bridge.validate(d.translate(m))['sha256']==digest(raw)
    if i>=len(lock):assert digest(raw) not in doc['sources']
    times=[]
    for j in range(110):
        t=time.perf_counter_ns()
        data=bridge.expand(d.translate(m))
        dt=(time.perf_counter_ns()-t)/1e6
        assert data==raw
        if j>=10: times.append(dt)
    report.writerow([path.relative_to(ROOT) if path.is_relative_to(ROOT) else path.name,
        'train' if i<len(lock) else 'held-out',len(raw),sum(r.startswith('d') for r in m['records']),
        len(enc.encode_ordinary(compact(base))),len(enc.encode_ordinary(compact(m))),
        round(statistics.median(times),4),round(sorted(times)[94],4),digest(raw)])
