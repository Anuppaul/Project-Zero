"""Independent differential tests and fresh matched process timings."""
from pathlib import Path
import csv,hashlib,os,random,resource,statistics,subprocess,sys,time
from oracle import packet,check,signer,public,SIZES
R=Path(__file__).resolve().parent
NATIVE=[str(R/'verify-release')]
ORACLE=[sys.executable,str(R/'oracle.py')]
P=packet()
assert P[:256]==(R/'release.envelope').read_bytes()
counts={}
def verify(label,b,expected):
    assert check(b)==(expected==0),(label,'oracle')
    p=subprocess.run(NATIVE,input=b,capture_output=True,timeout=5)
    assert (p.returncode,p.stdout,p.stderr)==(expected,b'',b''),(label,p.returncode,p.stderr)
    counts[label]=counts.get(label,0)+1
def flip(b,i,v):
    return b[:i]+bytes([b[i]^v])+b[i+1:]
def run():
    verify('valid',P,0)
    for i in range(256):
        for bit in range(8):verify('envelope bit flips',flip(P,i,1<<bit),1)
    off=256
    for n in SIZES:
        for i in sorted(set(range(0,n,127))|set(range(min(64,n)))|set(range(max(0,n-64),n))):
            verify('payload mutations',flip(P,off+i,1<<(i%8)),1)
        for k in (off-1,off,off+1,off+n-1,off+n):
            if k<len(P):verify('boundary truncation',P[:k],1)
        off+=n
    for n in list(range(257))+[len(P)-1,len(P)-64,len(P)//2]:
        verify('truncations',P[:n],1)
    for extra in (b'\0',b'X',P,b'Z'*65536):verify('extensions',P+extra,1)
    # A valid lab signature is not sufficient to override frozen identities.
    for index in (0,8,12,16,48,52,84,88,120,124,156,160):
        h=flip(P[:192],index,1)
        verify('re-signed changed header',h+signer().sign(h)+P[256:],1)
    h=bytearray(P[:192]); changed=flip(P,256,1)
    h[52:84]=hashlib.sha256(changed[256:256+SIZES[0]]).digest()
    h=bytes(h)
    verify('re-signed matching altered payload',h+signer().sign(h)+changed[256:],1)
    wrong=signer(b'Wrong lab key')
    h=P[:16]+public(wrong)+P[48:192]
    verify('wrong key supplied',h+wrong.sign(h)+P[256:],1)
    verify('wrong signer pinned header',P[:192]+wrong.sign(P[:192])+P[256:],1)
    verify('reordered artifacts',P[:256]+P[256+SIZES[0]:]+P[256:256+SIZES[0]],1)
    verify('duplicate artifact',P[:256]+P[256:256+SIZES[0]]*2+P[256+2*SIZES[0]:],1)
    for chunk in (1,31,4093,65536):
        proc=subprocess.Popen(NATIVE,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        for i in range(0,len(P),chunk):proc.stdin.write(P[i:i+chunk]);proc.stdin.flush()
        proc.stdin.close();proc.stdin=None
        out,err=proc.communicate(timeout=5)
        assert (proc.returncode,out,err)==(0,b'',b'')
        counts['fragmented input']=counts.get('fragmented input',0)+1
    p=subprocess.run(['sh','-c','exec 0<&-; exec "$1"','sh',NATIVE[0]],capture_output=True,timeout=5)
    assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'')
    counts['closed stdin']=1
    for k,v in counts.items():print(k,v)
    print('TOTAL',sum(counts.values()),'native assertions')
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return r.ru_utime+r.ru_stime
def timed(cmd,b):
    c=cpu();t=time.perf_counter_ns()
    p=subprocess.run(cmd,input=b,capture_output=True,timeout=5)
    wall=(time.perf_counter_ns()-t)/1e6;ct=(cpu()-c)*1000
    assert p.returncode==0 and p.stdout==p.stderr==b''
    return wall,ct
def bench():
    with (R/'run/benchmark.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(('repeat','pair','order','native_wall_ms','oracle_wall_ms','native_cpu_ms','oracle_cpu_ms'))
        for rep in range(2):
            rows=[]
            for i in range(60):
                order=[NATIVE,ORACLE] if i%2==0 else [ORACLE,NATIVE]
                vals={tuple(cmd):timed(cmd,P) for cmd in order}
                n,o=vals[tuple(NATIVE)],vals[tuple(ORACLE)]
                row=(n[0],o[0],n[1],o[1]);rows.append(row)
                w.writerow((rep+1,i+1,'native-first' if i%2==0 else 'oracle-first',*row))
            print('repeat',rep+1,'native/oracle wall then CPU medians ms',*[round(statistics.median(x),3) for x in zip(*rows)])
if __name__=='__main__':
    if sys.argv[1:]==['bench']:bench()
    else:run()
