"""Offline evidence checks. Run the VM commands separately for fresh observations."""
from components43c import code,components
import ast,gzip,hashlib,re,struct

def read(name,n,absent=False):
    if name in ('soak','quiet'):
        with gzip.open(code.HERE/(name+'.log.gz'),'rt') as f:log=f.read()
    else:log=(code.HERE/(name+'.log')).read_text()
    if name!='natural':
        assert not any(s in log for s in ('Traceback','AssertionError','STOP receipt')),name
    lines=re.findall(r'^QMP tcg KVM enabled False TPM (.+)$',log,re.M)
    tis=[dict(model='tpm-tis',options=dict(type='emulator',data=dict(chardev='chrtpm')),id='tpm0')]
    assert [ast.literal_eval(row) for row in lines]==([[]] if absent else [])+[tis]*n,name
    return log

def retry(meta):
    for file,count in [('natural',4),('legacy',3),('fixed',6)]:
        log=read(file,count)
        fixed=file=='fixed'
        cases=['eio','slow','wrap','timeout','retry','clean'] if fixed else ['eio','slow','trace']
        if file=='natural':
            cases.append('retry')
            assert 'STOP release (1572864, 12, 0, 0)' in log and 'PZ43:RESTORED' in log
            assert log.rstrip().endswith('AssertionError') and 'STOP rescue (0, 0, 0, 0)' in log
        pattern=r'^CASE (\w+) record (\w+) flush_s ([\d.]+) primary (\([\d, ]+\)) failed (\d) mirror \(0, 0, 0\)$'
        rows=re.findall(pattern,log,re.M)
        assert [x[0] for x in rows]==cases
        for name,record,elapsed,stats,eio in rows:
            live=fixed and name not in ('eio','timeout')
            magic,x,y,z=struct.unpack('<8sQQQ',bytes.fromhex(record))
            assert magic==(b'PZLIVE02' if live else b'PZFAIL02')
            if not live:assert x==0x8000000000000015 and y==1
            assert int(eio)==int(name=='eio')
            expected=(0,0,0) if name=='clean' else ((1572864,1,0) if live else (1572864,0,1572864))
            assert ast.literal_eval(stats)==expected
            if name=='slow':assert (float(elapsed)>=2)==fixed
            if name=='wrap':assert float(elapsed)>=5.25
            if name=='timeout':assert float(elapsed)>=7.9
            if file!='natural' or name!='retry':assert 'PASS '+name+' cold media, release and catalog TPM indices' in log
        if not fixed:
            row=re.search(r'TRACE pending RCX (\d+) (\d+) (\d+) alt 0xc0 DX 0x3f6 returns 0x1f253 0x1f9aa',log)
            assert 1048576>=int(row[1])>int(row[2])>int(row[3])>0
            trace=ast.literal_eval(re.search('TRACE bad 0x1f2bd RAX RCX RDX (.+)',log)[1])
            assert tuple(int(x,16) for x in trace[0])==(0xc0,0,0x3f6)
            print('PASS',file,'busy timeout, recorded trials',count)
            continue
        data=re.findall(r'^NATIVE (\w+) return (\w+) status (\w+) ticks (\d+) wraps (\d+) reason (\d+) timer 0xb008$',log,re.M)
        assert [x[0] for x in data]==cases
        for name,ret,status,ticks,wraps,reason in data:
            assert int(ret,16)==meta['rvas']['disk42_complete']+13
            assert int(reason)==dict(eio=2,timeout=3).get(name,0)
            assert int(status,16)==dict(eio=0x41,timeout=0xc0).get(name,0x50)
            assert (int(ticks)>=code.BUDGET)==(name=='timeout')
            if name in ('wrap','timeout'):assert int(wraps)>0
            if name in ('slow','wrap'):assert int(ticks)>code.HZ*(1.75 if name=='slow' else 5)
        print('PASS six R43-C boots, error, delays, rollover, timeout and cold recovery')
    clocks=read('clock',2)
    for name,n in [('wrong-base',1),('frozen',4)]:assert f'PASS synthetic {name} reason {n}' in clocks
    assert 'PASS fresh boot retried' in read('barrier',2)

def chain(meta,log):
    rows=re.findall(r'DECODE gen (\d+) app (\w+) references (\d+) noncanonical displacements (\d+) slot (\w+) anchor (\w+)',log)
    prev=bytes(32)
    for i in range(0,len(rows),2):
        current,child=rows[i:i+2]
        if i:assert rows[i-1]==current
        for gen,app,count,moved,slot,anchor in ([current,child] if i==0 else [child]):
            assert len(slot)==64 and int(count)==meta['reference_count']
            assert int(moved)==19*(int(gen)%2)
            prev=hashlib.sha256(prev+bytes.fromhex(slot)).digest()
            assert prev.hex()==anchor
    return rows

def recovery(meta):
    log=read('power',5)
    points=['mirror_compare','primary_write','db_before_extend','db_after_extend']
    assert log.count('PASS SIGKILL')==4
    for i,k in enumerate(points):
        assert f"PASS SIGKILL {k} RVA {hex(meta['rvas'][k])} writes ({int(i>=2)}, 1) generation {int(i==3)}" in log
    assert 'PASS post-commit loss of entire new primary bank' in log
    groups=[chain(meta,part) for part in log.split('PASS SIGKILL')[:-1]]
    assert all(g==groups[0] and [x[0] for x in g]==['0','1'] for g in groups)
    pending=read('inflight',3)
    rows=re.findall(r'^WAIT (\w+) role (\d) status 0xc0 ticks (\d+) primary (.+) mirror (.+)$',pending,re.M)
    assert [x[0] for x in rows]==['archive','primary']
    for i,(name,role,ticks,p,m) in enumerate(rows):
        assert int(role)==1-i and code.HZ//10<int(ticks)<code.BUDGET
        assert ast.literal_eval(p)==[(0,0,0),(1572864,0,1572864)][i]
        assert ast.literal_eval(m)==[(1572864,0,1572864),(1572864,1,0)][i]
        assert 'PASS cut during '+name+' flush, generation 0, both TPM indices intact' in pending
    assert 'PASS identical retry committed once' in pending
    repeats=[chain(meta,part) for part in pending.split('PASS cut during')]
    assert len(repeats)==3 and all(g==repeats[0] and len(g)==2 for g in repeats)
    for cpus in (2,4):
        log=read('cpu'+str(cpus),3)
        assert f'PASS R43 {cpus} vCPUs' in log and 'PASS missing mirror' in log
        assert re.findall(r'^PZLIVE02 boot (\d+)',log,re.M)==list('01200')
        rows=chain(meta,log)
        assert [r[0] for r in rows]==list('011223')
        assert [r[1] for r in rows]==['0x0','0x5601','0x5601','0x5600','0x5600','0x5600']
        for i in (1,3):assert 'both copies '+rows[i][4] in log
        assert 'UEFI writes (1572864, 12, 1, 0)' in log
    for file,model in [('cache','PC'),('secure-cache','Q35')]:
        log=read(file,3)
        assert int(re.search('PASS '+model+' cut inside repair, lost volatile bytes (\\d+)',log)[1])>=131072
        assert model+' resident entry 0 (1572864, 1, 0)' in log
        assert model+' resident entry 1 (0, 0, 0)' in log and log.count('stable after cut True')==2
    log=read('signed',2)
    assert 'PASS OVMF Secure Boot' in log and 'PASS signed selector refused' in log
    log=read('errors',5)
    assert log.count('PASS refused')==3 and 'PASS interrupted UEFI repair' in log
    assert 'sector 18 archive EIO' in log and 'PASS TPM unchanged' in log
    log=read('replay',3,True)
    assert 'PASS no TPM, no writes' in log and 'PASS replay of both complete seed disks rejected' in log
    assert 'PASS current archive alone restored' in log and len(chain(meta,log))==2
    log=read('media',0)
    assert log.count('PASS offline desktop')==3 and 'PASS offline release, archive and committed anchor match' in log
    print('PASS two release chains, four publication boundaries, both pending flushes, cache loss on PC and Q35, media, signed boot, storage errors and replay')

def stability(name,minimum,n):
    log=read(name,1)
    start=re.search(r'START R43 (\d+) vCPUs, seconds requested (\d+) frames (\d+)',log)
    row=re.search(r'PASS elapsed ([\d.]+) cycles (\d+) edits (\d+) frames (\d+) restart checks (\d+) longest cycle s ([\d.]+) no reboot, disk and TPM verified',log)
    assert int(start[1])==n and float(row[1])>=int(start[2])>=minimum
    cycles,edits,frames,restarts=map(int,row.groups()[1:5])
    assert edits==2*cycles and restarts==(cycles+9)//10 and frames>=edits
    assert log.count('PZLIVE02 boot')==1 and log.count('PASS private RW/NX pages 392 user roots 3 no W+X')==1+restarts
    actual=re.findall(r'PASS live slot 2 generation 1 id 0x40200001 v 1 value (\d) RX/RO/RW, 8 denied management calls',log)
    expected='0'+''.join('100' if i%10==0 else '10' for i in range(cycles))
    assert ''.join(actual)==expected
    samples=re.findall(r'^SAMPLE (\d+) ([\d.]+) frames (\d+) restart (\d+)$',log,re.M)
    assert len(samples)==cycles//20
    last=0
    base=int(start[3])
    for i,(num,t,current,r) in enumerate(samples,1):
        assert int(num)==20*i and int(r)==2*i and last<float(t)<=float(row[1])
        assert base<int(current)<=int(start[3])+frames
        last=float(t)
        base=int(current)
    print('PASS elapsed, cycles, edits, frames, restarts, worst cycle',*row.groups())

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable verification assertions')
    config=read('config',0)
    assert 'Selected tcg' in config and 'PASS 3 socketpair cycles' in config
    meta=components()
    retry(meta)
    recovery(meta)
    stability('quiet',90,1)
    stability('soak',900,2)
