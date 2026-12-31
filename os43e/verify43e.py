"""Independent byte checks and cross-checks on the retained VM evidence."""
import ast,hashlib,math,re,sys
from components43e import HERE,PLAN,components
from pathlib import Path

def rows(log,tag):
    return [line[len(tag)+1:] for line in log.splitlines() if line.startswith(tag+' ')]

def digest(s):
    return hashlib.sha256(bytes(32)+bytes.fromhex(s)).hexdigest()

def read(root,name,boots,successful):
    log=(root/(name+'.log')).read_text()
    assert not any(error in log for error in ('Traceback','AssertionError','STOP diagnostic'))
    assert 'PASS sbverify resident primary spare, disposable key removed' in log
    q=rows(log,'QMP')
    assert len(q)==boots and all(r.startswith('tcg KVM enabled False TPM ') for r in q)
    assert all("'model': 'tpm-tis'" in r and "'type': 'emulator'" in r for r in (q[:-1] if name=='denial' else q))
    if name=='denial':assert q[-1].endswith('TPM []')
    seed=rows(log,'SEED')[0].split()
    s=rows(log,'SIGNED')[0].split()
    assert s[0]=='10248' and s[2]=='64520' and s[:2]==seed[3:5]
    base=rows(log,'BASE')[0].split()
    assert digest(s[-1])==base[2]==seed[-1]
    audits=[x.split() for x in rows(log,'AUDIT')]
    assert len(audits)=={'trust':2,'drill':3}.get(name,boots)
    for i,a in enumerate(audits):
        assert len(a)==4 and all(re.fullmatch('[0-9a-f]{64}',v) for v in a)
        assert a[2:]==base[2:]
        assert (a[1]!=base[1])==(name=='denial' and i==6)
    frames=rows(log,'FRAME')
    assert len(frames)==successful and len(rows(log,'BOOT'))==successful
    assert all(x=='7c971196bd5e45ea8ddc74096220565523ad7d26c2628984102847f6a0684b73' for x in frames)
    return log,base,audits

def boots(log,cases):
    actual=rows(log,'BOOT')
    assert len(actual)==len(cases)
    for record,(total,parts,bank) in zip(actual,cases):
        prefix,post=record.split(' release ')
        source,_,secs=prefix.split()
        assert math.isfinite(float(secs)) and float(secs)>0 and int(source)==int(parts is not None)
        ops,tags=post.split(' events ')
        writes,count,flush,failed=ast.literal_eval(ops)
        assert writes==total and failed==0 and count==len(parts or [])+bank and flush>=count
        want=[] if parts is None else ['SOURCE','ADMITTED',*[p.upper() for p in parts],'VERIFIED']
        assert ast.literal_eval(tags)==want

def evidence(root):
    allparts=[p[0] for p in PLAN]
    complete=(1588224,allparts,1)
    clean=(0,None,0)
    erased=(15360,allparts,0)
    meta=(4608,allparts[1:],0)
    file=(10752,['file'],0)
    log,base,a=read(root,'full',8,8)
    boots(log,[complete,clean,clean,(0,[],0),file,file,meta,clean])
    assert a[:6]==[base]*6 and a[6]==a[7]!=base
    assert log.count('PASS signed install refused and Goals live')==2
    assert 'PASS no spare and no archive' in log and 'PASS final independent cold start' in log
    print('PASS eight desktop boots, file-only and metadata-only writes, two independent cold starts')
    log,base,a=read(root,'denial',9,0)
    names='front rear fat dir claim duplicate archive setup no-tpm'.split()
    actual=rows(log,'DENY')
    assert len(actual)==len(names)
    for i,k in enumerate(names):
        expected=['SOURCE'] if i<4 else (['SOURCE','ADMITTED'] if i==6 else [])
        assert actual[i]==k+' '+repr(expected)
        assert 'PASS '+k+' no writes or resident entry' in log
    assert len({v[0] for v in a[:6]})==6 and len({v[0] for v in a[5:]})==1
    log,base,a=read(root,'trust',4,1)
    boots(log,[complete])
    pin=rows(log,'SIGNED')[0].split()[-1]
    assert int(pin,16)^int(rows(log,'ALTERNATE')[0].split()[0],16)==1<<248
    for kind in ('pin','anchor'):assert len(rows(log,'PASS '+kind+' unchanged primary, archive and TPM'))==1
    first,second=[rows(log,'PASS '+name+' unchanged primary, archive and TPM')[0].split()[-4:] for name in ['pin','anchor']]
    assert first==a[0] and second[:2]==first[:2] and second[2]!=first[2] and second[3]==first[3]
    assert first[0]!=base[0] and a[-1]==base and 'PASS same damaged primary recovered' in log
    assert 'PASS read-only signed rescue ESP' in log and 'no ESP writes' in log
    print('PASS eleven refusals, both matching bindings restored, original bank-only spare unchanged')
    log,base,a=read(root,'power',14,5)
    boots(log,[erased,(512,['vbr'],0),clean,erased,meta])
    total=0
    cuts=rows(log,'CUT')
    assert len(cuts)==7
    for i,(name,_,n) in enumerate(PLAN):
        total+=n*512
        assert cuts[i]==name+' '+repr((total,i,n*512))
    assert rows(log,'FAULT')==['flush (10752, 0, 10752)','readback (10752, 1, 0)']
    assert [i for i,r in enumerate(a) if r==base]==[1,8,9,11,13]
    assert a[0]==a[10] and a[2]==a[12] and len({tuple(v) for v in a})==8
    assert 'PASS cold boot following VBR retry' in log
    assert rows(log,'PASS stopped and retried')==['flush','readback']
    print('PASS seven interrupted transfers, two I/O faults, durable prefix checks and retries')
    log,base,a=read(root,'drill',2,2)
    boots(log,[complete,clean])
    assert a==[base]*3 and rows(log,'BASE')==[' '.join(base)]*2
    assert 'PASS recovered a copy and cold booted without either recovery disk, source unchanged' in log
    assert rows(log,'PASS refuse')==['prepare FileExistsError','drill ValueError']
    signed=(root/'signed.log').read_text()
    assert signed.strip().endswith('COMPLETE signed tcg') and 'Traceback' not in signed
    assert len(rows(signed,'QMP'))==2
    assert all('tcg KVM enabled False' in q and 'tpm-tis' in q for q in rows(signed,'QMP'))
    assert 'PASS signed selector refused SetupMode' in signed and 'exact pinned repair' in signed
    print('PASS private bundle drill and signed R43-D regression')
    print('PASS 39 QMP sessions including one missing-TPM control and three predecessor sessions')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    assert len(sys.argv)<=2
    components()
    evidence(Path(sys.argv[1]) if len(sys.argv)==2 else HERE)
