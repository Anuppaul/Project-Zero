"""Seeded independent ASCII grammar/identity oracle; disposable state only."""
import csv,random,re,runpy,subprocess as sp,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23i/test.py'));A,stage,rec,image=(T[k] for k in ('A','stage','rec','image'))
ASCII_WS=b' \t\n\r\v\f';MAX=2**63-1
PAT=re.compile(rb'\+?[0-9](?:_?[0-9])*')
def oracle(raw):
    v=raw.strip(ASCII_WS)
    if len(raw)>128 or not PAT.fullmatch(v):return None
    g=int(v)
    return g if 1<=g<=MAX else None
def main():
    rng=random.Random(230202);cases=[]
    for g in [1,2,9,10,99,100,MAX-1,MAX]+[rng.randrange(1,MAX+1) for _ in range(152)]:
        digits='0'*rng.randrange(0,30)+str(g)
        val=''.join(x+('_' if i+1<len(digits) and rng.randrange(3)==0 else '') for i,x in enumerate(digits))
        raw=(rng.choice(['','+'])+val).encode()
        raw=bytes(rng.choice(ASCII_WS) for _ in range(rng.randrange(5)))+raw+bytes(rng.choice(ASCII_WS) for _ in range(rng.randrange(5)))
        assert oracle(raw)==g
        cases.append(('generated-match',raw,g));cases.append(('generated-stale',raw,1 if g!=1 else 2))
    for _ in range(400):
        raw=bytes(rng.choice(b'0001112389_+-. \t\n\v\r\f\xff') for _ in range(rng.randrange(0,70)))
        g=oracle(raw)
        cases.append(('grammar-random',raw,g if g is not None and rng.randrange(2)==0 else 1))
    for n in (19,20,63,64,127,128,129,130,255,256):
        for raw in (b'0'*(n-1)+b'1',b'9'*n,b' '*n,b'+'+b'0'*(n-2)+b'1'):
            cases.append(('length-boundary',raw,1))
    counts={}
    with tempfile.TemporaryDirectory() as td,(R/'run/generation.csv').open('w',newline='') as f:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700);s=stage(root);A.operate(root,'activate',0,s.name)
        d=t/'storage';d.mkdir(mode=0o700);j=d/'versions.pzt';prior=image([rec(1,{1:b'prior'})]);j.write_bytes(prior);j.chmod(0o600)
        w=csv.writer(f);w.writerow(('kind','raw_gen_hex','state_gen','oracle_gen','expected_status','status','diag'))
        for kind,raw,g in cases:
            exact=A.encode({'generation':g,'current':s.name,'previous':None});p=root/A.STATE;p.write_bytes(exact)
            parsed=oracle(raw);status=0 if parsed==g else 125
            err=(b'' if status==0 else (b'active launch refused: invalid generation or stage\n' if parsed is None else b'active launch refused: committed identity or state\n'))
            q=sp.run([R/'launch-active',root,raw,s.name,'store-check',d],capture_output=True,timeout=3)
            w.writerow((kind,raw.hex(),g,parsed,status,q.returncode,q.stderr.decode('ascii').strip()))
            assert (q.returncode,q.stdout,q.stderr)==(status,b'',err),(kind,raw,g,parsed,q.returncode,q.stderr)
            assert p.read_bytes()==exact and j.read_bytes()==prior and not (d/'.pz-txn-pending').exists()
            counts[status]=counts.get(status,0)+1
    print('TOTAL',len(cases),'seeded grammar/identity cases; exact result and state preservation per case; statuses',counts)
if __name__=='__main__':main()
