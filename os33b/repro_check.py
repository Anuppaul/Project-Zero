"""External reproducibility and independent native RSA benchmark."""
import sys,json,hashlib,time,statistics
from pathlib import Path
from layout import image,package
import manifest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os31n'))
from crypto_check import build
def run():
    data=json.loads(Path(__file__).with_name('public_fixtures.json').read_text());mod=bytes.fromhex(data['modulus'])
    for mode in ('cycle','reject','fault','no_launch'):
        a,la=image(mod,mode);b,lb=image(mod,mode)
        assert a==b and la==lb
        assert mod in a and len(mod)==256
        for f in data['cases']:assert bytes.fromhex(f['package']) not in a
        print(mode,len(a),hashlib.sha256(a).hexdigest(),'two identical builds; no runtime package embedded')
    memory,f=build();row=data['cases'][0];pkg=bytes.fromhex(row['package']);sig=bytes.fromhex(row['signature'])
    t=[]
    for i in range(101):
        start=time.perf_counter_ns();ret=f['n_verify'](pkg,len(pkg),sig,mod);elapsed=time.perf_counter_ns()-start
        assert ret==0
        if i:t.append(elapsed/1e6)
    t.sort()
    print('Native RSA-2048 verification, 192-byte manifest, 100 host executions after warmup: median %.3f ms; p95 %.3f ms; min %.3f ms; max %.3f ms'%(statistics.median(t),t[94],t[0],t[-1]))
    # Code and data are from the host literal-byte crypto check; this is not a
    # guest scheduling or end-to-end runtime admission latency.
if __name__=='__main__':run()
