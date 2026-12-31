"""Cross-check stored GPT, firmware, device, cold start and TPM observations."""
import ast,math,re,hashlib,sys
from pathlib import Path
from components43f import HERE,components,RANGES

NAMES=[n.upper() for n,_,_ in RANGES]
SIZES={n.upper():k*512 for n,_,k in RANGES}
FRAME='7c971196bd5e45ea8ddc74096220565523ad7d26c2628984102847f6a0684b73'
COUNT={'base':4,'before':2,'after':3,'check':10,'power':12,'deny':16,'drill':3,'binding':4}

def rows(log,tag):
    return [r[len(tag)+1:] for r in log.splitlines() if r.startswith(tag+' ')]

def read(root,name):
    log=(root/(name+'.log')).read_text()
    assert not any(s in log for s in ['Traceback','AssertionError','STOP diagnostic'])
    assert 'PASS sbverify resident primary spare, disposable key removed' in log
    count=COUNT[name]
    q=rows(log,'QMP')
    assert len(q)==count,(name,len(q))
    for i,line in enumerate(q):
        assert line.startswith('tcg KVM enabled False TPM ')
        if name=='deny' and i==count-1:assert line.endswith('TPM []')
        else:assert "'model': 'tpm-tis'" in line and "'type': 'emulator'" in line
    signed,=rows(log,'SIGNED')
    sig=signed.split()
    seed=rows(log,'SEED')[0].split()
    assert sig[:2]==seed[3:5] and sig[0]=='10248'
    assert sig[2]==('64520' if name in ('base','before') else '67592')
    base=rows(log,'BASE')[0].split()
    assert hashlib.sha256(bytes(32)+bytes.fromhex(sig[-1])).hexdigest()==base[2]==seed[-1]
    audit=[s.split() for s in rows(log,'AUDIT')]
    assert len(audit)=={'base':0,'drill':4}.get(name,count),(name,len(audit))
    for i,a in enumerate(audit):
        assert len(a)==4 and all(re.fullmatch('[a-f0-9]{64}',v) for v in a)
        assert a[2:]==base[2:] and (a[1]!=base[1])==(name=='deny' and i==13)
    return log,base,[a[0] for a in audit]

def boots(log,cases):
    # None is an ordinary cold boot. A tuple lists the GPT writes,
    # the bank and ESP bytes, and any independently observed firmware I/O.
    actual=rows(log,'BOOT')
    assert len(actual)==len(cases) and rows(log,'FRAME')==[FRAME]*len(cases)
    serial=iter(rows(log,'SERIAL'))
    for record,case in zip(actual,cases):
        left,tail=record.split(' release ')
        mode,_,elapsed=left.split()
        assert int(mode)==int(case is not None)
        assert math.isfinite(float(elapsed)) and float(elapsed)>0
        ops,esp=tail.split(' events ')
        size,count,flushed,errors=ast.literal_eval(ops)
        assert not errors
        if case is None:
            assert not size and not count and esp=='[]'
            continue
        names,extra,fw=case
        expected=sum(SIZES[n] for n in names)+extra+fw
        other={0:0,1588224:8,1583616:2}[extra]
        assert size==expected and count==len(names)+other+(2 if fw else 0)
        assert flushed>=len(names)+other+1
        lines=ast.literal_eval(next(serial)).decode().splitlines()
        tags=[s[6:] for s in lines if s.startswith('PZ43F:')]
        assert tags==['CHECKED',*names,'VERIFIED']
        assert lines.index('PZ43:SECURE')<lines.index('PZ43F:CHECKED')<lines.index('PZ43E:ADMITTED')
        assert lines.index('PZ43E:ADMITTED')<lines.index('PZ43F:VERIFIED')<lines.index('PZ43E:VERIFIED')<lines.index('PZREL:SUCCESS')
        if extra:
            assert lines.index('PZ43:RESTORED')<lines.index('PZ43F:'+names[0])
            assert lines.index('PZ43E:FILE')>lines.index('PZ43F:VERIFIED')
        assert ast.literal_eval(esp)==[s[6:] for s in lines if s.startswith('PZ43E:')]
    assert next(serial,None) is None

def evidence(root):
    log,_,_=read(root,'base')
    assert len(rows(log,'BEFORE'))==4
    for n,s in zip(['both','primary','backup','mbr-primary'],rows(log,'BEFORE')):
        assert s.startswith(n+' ')
        if n in ['primary','backup']:assert '(16896, 2, 0, 0)' in s and 'PZREL:SUCCESS' in s
        else:assert '(0, 0, 0, 0)' in s and 'PZREL:FAIL' in s
    assert rows(log,'DISK')==['both same True restored False','primary same False restored True',
                              'backup same False restored True','mbr-primary same True restored False']
    for name in ('before','after'):
        log,base,a=read(root,name)
        lines=rows(log,'BARRIER')
        assert len(lines)==len(a)
        for i,line in enumerate(lines):
            lba,table=(131071,131039) if i==1 else (1,2)
            fail=i==2
            old=name=='before'
            stored=not (fail or old)
            assert stored==(a[i]==base[0])
            stats=(16896,1,0) if stored else (16896,0,16896)
            seq=[] if old else (['CHECKED'] if fail else ['CHECKED','VERIFIED'])
            assert line==' '.join(map(str,['prior' if old else 'current',lba,fail,stats,
                  [(lba,512),(table,16384)],'live',not fail,'events',seq]))
    print('PASS firmware-only I/O, two reproduced losses, two durable repairs and flush refusal')
    log,base,a=read(root,'check')
    complete=(NAMES,1588224,0)
    file=(NAMES,1583616,0)
    firmware=([],0,16896)
    boots(log,[complete,None,([],0,0),([NAMES[1],NAMES[3]],0,0),(NAMES[2:],0,0),
               (NAMES[:2]+[NAMES[4]],0,0),(NAMES[4:],0,0),([NAMES[0],NAMES[2]],0,0),firmware,firmware])
    assert len(set(a))==1 and a[0]!=base[0] and 'PASS independent boot' in log
    assert 'PASS recovered both sides' in log
    print('PASS ten functional sessions, five canaries, exact writes and cold desktop')
    log,base,a=read(root,'power')
    cuts=rows(log,'CUT')
    assert len(cuts)==5
    for i,(n,line) in enumerate(zip(NAMES,cuts)):
        names=NAMES[max(0,i-1):i+1]
        expected=(sum(SIZES[k] for k in names),int(i>0),SIZES[n])
        assert line==n.lower()+' '+repr(expected)+' '+repr(['CHECKED']+names)
    assert rows(log,'FAULT')==['flush (16384, 0, 16384)']+[k+' (16384, 1, 0)' for k in ['readback','drift','claim']]
    assert len(set(a[:5]))==5 and base[0] not in a[:5]
    assert a[5:]==[base[0],base[0],a[0],a[1],a[1],a[1],base[0]]
    boots(log,[(NAMES[4:],0,0),None,(NAMES[1:],0,0)])
    print('PASS five chained power cuts and four fault injections')
    log,base,a=read(root,'deny')
    assert rows(log,'DENIED')==[n+' no writes or launch' for n in 'conflict geometry partition mbr name pin'.split()]
    names='front rear fat dir claim duplicate archive setup no-tpm'.split()
    assert [v.split()[0] for v in rows(log,'DENY')]==names
    for n in names:assert 'PASS '+n+' no writes or resident entry' in log
    assert len(set(a[:6]))==6 and a[6]==base[0] and len(set(a[12:]))==1
    boots(log,[file])
    log,base,a=read(root,'binding')
    assert rows(log,'ORDINARY')==[str(l)+' (16896, 1, 0) spare absent' for l in (1,131071)]
    foreign,=rows(log,'PASS foreign TPM refused')
    assert foreign!=base[2] and a[0]==a[1]==a[3]==base[0]!=a[2]
    boots(log,[file])
    print('PASS sixteen refusals, two ordinary durability checks and matching retries')
    log,base,a=read(root,'drill')
    boots(log,[(NAMES,0,0),complete,None])
    assert a==[base[0]]*4 and rows(log,'BASE')==[' '.join(base)]*2
    assert rows(log,'PASS refuse')==['prepare FileExistsError','drill ValueError']
    assert 'PASS repeatable copy drill' in log
    print('PASS private copy and corruption controls, total QMP sessions',sum(COUNT.values()))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    components()
    evidence(Path(sys.argv[1]) if len(sys.argv)>1 else HERE)
