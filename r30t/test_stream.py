"""Actual static pipeline, external verification against independent HarfBuzz."""
from pathlib import Path
import sys,struct,subprocess as sp,random,time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30s'))
from test_text import Mixed,oracle

def event(op,s='',a=0,b=0):
    bts=s.encode()
    return struct.pack('<4I',op,len(bts),a,b)+bts

def run(path,data,valid=True):
    p=sp.run([path],input=data,capture_output=True,timeout=4)
    assert p.returncode==int(not valid) and not p.stderr,(path,p.returncode)
    if not valid:assert p.stdout==b''
    return p.stdout

def check_shape(o,packet,state):
    length,c,a,n,p=struct.unpack_from('<5I',state)
    committed=state[20:20+length].decode()
    pending=state[1044:1044+n].decode()
    h=struct.unpack_from('<8I',packet)
    assert len(packet)==32+h[5]*32 and h[6:]==(0,0)
    if n:
        parts=[(state[20:20+c].decode(),0,0),(pending,c,1),(state[20+c:20+length].decode(),c+n,0)]
        assert h[0:5]==(length+n,c+p,(c+p if a==c else a+(n if a>c else 0)),c,c+n),(h,c,a,n,p)
    else:
        parts=[(committed,0,0)]
        assert h[0:5]==(length,c,a,0xffffffff,0xffffffff)
    rows=[]
    for s,off,pre in parts:
        raw=oracle(o,s)
        for g in struct.iter_unpack('<IiiiII',raw):
            lo,hi=g[4]+off,g[5]+off
            # Selection intersects original committed bytes, excluding pending.
            l,r=sorted((c,a))
            if pre:sel=0
            else:
                x,y=lo-(n if off>=c+n and n else 0),hi-(n if off>=c+n and n else 0)
                sel=int(l<r and x<r and l<y)*2
            rows.append((*g[:4],lo,hi,pre|sel,0))
    assert list(struct.iter_unpack('<IiiiIIII',packet[32:]))==rows,(committed,pending,c,a,h,rows)

def main(old,new):
    o=Mixed(); rng=random.Random(293)
    texts=['','বাংলা','কিংবা','Project Zero','অ্যাপ্লিকেশন','কর্ম সূর্য বাড়ি','সংগীত এগ','Café','বাংলা\nEnglish','কুঁ কিঁ','সফটওয়্যার']
    states=[]
    for s in texts:
        b=s.encode()
        states.append(run(old,event(1,s)))
        # Select whole document in both directions and stage pending Bengali.
        for c,a in ((0,len(b)),(len(b),0),(len(b),len(b))):
            for p in ('','প্রিয়','অ্যাপ','English'):
                events=event(1,s)+event(3,a=c,b=a)+event(0,p,a=len(p))
                states.append(run(old,events))
                states.append(run(old,events+event(2)))
                if p:states.append(run(old,events+event(6)))
    for i in range(80):
        s=' '.join(rng.choices(texts[1:],k=rng.randrange(1,6)))
        states.append(run(old,event(1,s)+event(0,'দৌড়',a=4)))
    # The full 1,024 + 1,024 input capacities and a stream larger than 64 KiB.
    states.append(run(old,event(1,'A'*1024)+event(0,'B'*1024,a=1024)))
    for state in states:check_shape(o,run(new,state),state)
    for bad in [b'',bytes(2067),bytes(2069),bytes(2068)+b'x',b'\xff'*2068,struct.pack('<5I',1025,0,0,0,0)+bytes(2048)]:
        run(new,bad,False)
    # Measure realistic process round-trip, with output comparison included.
    state=states[-1];want=run(new,state)
    times=[]
    for i in range(31):
        t=time.perf_counter_ns();assert run(new,state)==want;times.append(time.perf_counter_ns()-t)
    print('PASS',len(states),'native edit-to-display streams, 6 refusal streams, 2,048-byte combined capacity')
    print('Median process elapsed ns:',sorted(times)[15],'samples:',times)
    o.close()

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
