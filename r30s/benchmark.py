"""Paired wall-clock measurements of exact native ABI and static executable calls."""
from test_text import setup,oracle,Mixed,PREVIEW,Path,C,sys
import statistics,time,platform,json,subprocess as sp
data,desc,old,doc,ink=setup(Path(sys.argv[1]))
apps=Path(sys.argv[2])
o=Mixed()
def report(t):
    return dict(median_ns=round(statistics.median(t)),min_ns=round(min(t)),
                max_ns=round(max(t)),samples_ns=[round(n) for n in t])
def bind(f,s):
    raw=s.encode()
    buf=C.create_string_buffer(73728)
    want=oracle(o,s)
    args=(raw,len(raw),desc,32,buf,3072)
    def call():return f(*args)
    assert call()*24==len(want) and buf.raw[:len(want)]==want
    return call
def timed(f,n):
    start=time.perf_counter_ns()
    for _ in range(n):f()
    return (time.perf_counter_ns()-start)/n
results={}
for name,s in [('english','Project Zero AVATAR office '*8),('mixed','Project বাংলা English কলকাতা '*5),('extended',PREVIEW*3)]:
    calls={290:bind(doc,s)}
    if name!='extended':calls[181]=bind(old,s)
    else:assert old(s.encode(),len(s.encode()),desc,32,None,0)==-95
    samples={k:[] for k in calls}
    for call in calls.values():timed(call,100)
    for j in range(15):
        for k in list(calls)[::1 if j%2==0 else -1]:
            samples[k].append(timed(calls[k],500))
    results[name]=dict(text=s,utf8_bytes=len(s.encode()),batch=500,
                       abi={str(k):report(t) for k,t in samples.items()})
for name in ('text-shape','text-ink'):
    exe=apps/name
    want=sp.check_output([exe],input=PREVIEW.encode(),timeout=5)
    def launch():
        assert sp.check_output([exe],input=PREVIEW.encode(),timeout=5)==want
    results[name]=dict(output_bytes=len(want),process=report([timed(launch,1) for _ in range(31)]))
o.close()
print(json.dumps(dict(machine=platform.machine(),kernel=platform.release(),
                      python=platform.python_version(),workloads=results),indent=2,ensure_ascii=False))
