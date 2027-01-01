"""Check emitted bytes, guest evidence, caller-visible transfer counts and NV chains."""
from pathlib import Path
import ast,hashlib,sys,struct,statistics,math,re
from functools import lru_cache
import components43i as component

HERE=Path(__file__).resolve().parent
# sector count, additional independent desktop boots, ordered requests
CASES={
'flow':(196613,1,'format put put grow put rename delete put put list get get scrub'),
'home':(196613,2,'format save-home restore-home restore-home'),
'bridge':(131072,2,'format export-home get put !import-home !import-home !import-home import-home save-home !save-home !save-home restore-home'),
'repair':(163847,1,'format put put get scrub scrub scrub !get !scrub scrub delete !list !get'),
'loss':(262144,1,'format grow put delete put save-home restore-home scrub get !get'),
'power':(147457,0,'format put get get get get get get !put'),
'deny':(135169,0,'!format !format format put !put !put !grow !grow !delete !format !get !put !delete !rename !rename !rename get delete put get'),
'drill':(262144,1,'format grow put list get')}
MUTATE={'format','grow','rename','put','delete','save-home','export-home'}
def H(v):return hashlib.sha256(v).digest()
def un(s):
    assert re.fullmatch('[0-9a-f]{64}',s)
    return bytes.fromhex(s)
def rows(log,k):return [line[len(k)+1:] for line in log.splitlines() if line.startswith(k+' ')]
def single(log,k):
    row,=rows(log,k)
    return row

@lru_cache(None)
def code_hash(n):return H(component.build(n)[0]).hex()

def roots(log,n,suite):
    assert single(log,'SERVICE')==f'{n} 14410 {code_hash(n)} 14'
    sig=single(log,'SIGNATURES').split()
    assert sig[:2]==['8388608','62472'] and sig[3:]==['four','verified,','key','removed']
    un(sig[2])
    size,eui,pair,pin,primary,anchor,catalog,archive,spare=single(log,'PROFILE').split()
    assert int(size)==n and single(log,'BASE').split()[1:]==[archive,anchor,catalog]
    pair=bytes.fromhex(pair)
    pci=bytes.fromhex('02010c00d041030a000000000101060000')
    end=bytes.fromhex('7fff0400')
    target=pci+bytes.fromhex('0b0317100001000000')+int(eui).to_bytes(8,'big')+end
    mirror=pci+b'\x0c'+end
    grant=H(b'PZ43H001'+pair+un(pin)+un(primary)+un(catalog)+target+mirror+struct.pack('<IQ',512,n))
    ready=H(bytes(32)+grant)
    bound=H(ready+H(b'PZ43H-BIND'+grant))
    spent=H(bound+H(b'PZ43H-SEAL'+grant))
    assert single(log,'POLICY').split()==[v.hex() for v in (grant,ready,bound,spent)]
    assert single(log,'NV spent')==spent.hex()
    maximum=(n-33-112640-528)//8
    token=H(b'PZFSI001'+spent+mirror+pci+b'\x0e'+end+struct.pack('<III',112640,528,maximum))
    chain=[H(bytes(32)+token)]
    assert single(log,'VOLUME')==f'{token.hex()} {chain[0].hex()} {maximum}'
    if suite=='drill':
        payload=bytes(range(251))*553
        for gen,quota in enumerate([16,8192,8192],1):
            m=bytearray(131584)
            struct.pack_into('<32s8sQII16sII',m,0,chain[-1],b'PZFSI001',gen,quota,34 if gen==3 else 0,pair,maximum,528)
            if gen==3:struct.pack_into('<4I64s32s',m,512,1,0,len(payload),34,b'report.bin',H(payload.ljust(34*4096,b'\0')))
            chain.append(H(chain[-1]+H(m)))
        assert single(log,'EXTRACTED')=='138803 '+H(payload).hex()
        assert single(log,'VOLUME_PAGES')=='3 34 8192 18617'
        assert single(log,'FILE')=="0 34 138803 'report.bin'"
        assert rows(log,'REFUSED')==['FileExistsError','choose an unused']
    else:
        for row in rows(log,'COMMIT'):
            num,quota,used,sha=row.split()
            assert int(num)==len(chain) and 0<=int(used)<=int(quota)<=maximum
            chain.append(H(chain[-1]+un(sha)))
        assert single(log,'PARTITION').split()[:2]==['112640',str(n-34)]
        seen={}
        for row in rows(log,'DISKS'):
            gen,p,r,root=row.split()
            assert un(root)==chain[int(gen)] and un(p)!=un(r)
            # A destroyed partition loses its inactive slot. Scrub recovers
            # current records only. The full image oracle checks every byte.
            if suite=='loss' and gen=='6' and '6' in seen:
                assert seen['6'].split()[2:]==[r,root] and seen['6'].split()[1]!=p
                assert seen.setdefault('recovered',row)==row
            else:assert seen.setdefault(gen,row)==row
        if suite=='loss':
            assert 'recovered' in seen
            assert log.index(seen['6'])<log.index('LOST ')<log.index('RESULT scrub')<log.index(seen['recovered'])
            assert log.count(seen['6'])==1 and log.count(seen['recovered'])==4
        assert set(str(i) for i in range(1,len(chain)))<=set(seen)
    return chain

def verify(suite,log):
    n,independent,ops=CASES[suite]
    assert 'Traceback' not in log and log.splitlines()[-1].startswith('PASS ')
    chain=roots(log,n,suite)
    ops=ops.split()
    results=rows(log,'RESULT')
    gs=rows(log,'GUEST')
    assert len(ops)==len(results)==len(gs)
    qmp=rows(log,'QMP')
    assert len(qmp)==1+len(ops)+independent+(7 if suite=='power' else 0)
    assert all(s.startswith('tcg KVM enabled False TPM ') and "'tpm-tis'" in s and "'emulator'" in s for s in qmp)
    assert len(rows(log,'DESKTOP'))==independent
    launched=1+independent
    gen=denied=0
    times=[]
    for index,(intent,result,guest) in enumerate(zip(ops,results,gs)):
        op,seq,status,p,r,box,spare,root,seconds=result.split()
        tag,version,receipts=guest.split(' ',2)
        events=ast.literal_eval(receipts)
        assert status in ('ok','deny') and tag==op and version==seq and spare=='0'
        assert intent==('!' if status=='deny' else '')+op
        assert events[:2]==['AUTHORIZED','DEVICES'] and math.isfinite(float(seconds)) and float(seconds)>0
        times.append(float(seconds))
        if suite=='power' and index==7:gen+=1
        if status=='deny':
            denied+=1
            assert p==r==box=='0' and 'DONE' not in events and 'COMMITTED' not in events
        else:
            assert int(seq)==gen and events[-1]=='DONE' and events[2]=='LAYOUT'
            if not op.endswith('-home'):launched+=1
            if op=='format':
                assert events[3:6]==['BLANK','REAR','FRONT'] and gen==0
                assert (p,r,box)==('165376','131584','0')
            else:assert events[3]=='MOUNTED'
            if op in MUTATE:
                gen+=1
                assert events[-4:]==['REPLICATED','STAGED','COMMITTED','DONE'] and box=='0'
                if op in ('put','save-home','export-home'):
                    assert events[-6:-4]==['DATA_COPY','DATA'] and p==r
                    assert 1<=(int(p)-131584)//4096<=256 and not (int(p)-131584)%4096
                elif op!='format':assert p==r=='131584'
            else:
                assert 'COMMITTED' not in events
                if op!='scrub':assert p==r=='0'
                if op=='get':assert int(box)>=4608 and int(box)%4096==512
                elif op=='list':assert box=='131584'
                else:assert box=='0'
        assert un(root)==chain[gen]
    assert len(chain)==gen+1
    assert len(rows(log,'PZLIVE02'))==len(rows(log,'PASS private'))==launched
    if suite=='flow':
        assert [tuple(map(int,row.split()[:5])) for row in rows(log,'ALLOC')]==[
            (2,0,0,3,8500),(3,1,3,1,2048),(5,0,4,256,1048576),(8,1,0,1,0),(9,2,1,3,12287)]
        assert rows(log,'CONTENT')==['1048576 '+H(bytes(range(256))*4096).hex(),'0 '+H(b'').hex()]
        assert results[10].split()[5]=='1049088' and results[-1].split()[3:6]==['0']*3
    if suite in ('home','bridge'):
        writes=rows(log,'WORK')
        assert [int(v.split()[0]) for v in writes]==([0,3584,0] if suite=='home' else [0,0,0,0,3584,0,0,0,3584])
        assert writes[-1].split()[1]==writes[1 if suite=='home' else 4].split()[1]==rows(log,'DESKTOP')[-1].split()[1]
    if suite=='repair':
        assert len(rows(log,'DAMAGE'))==7
        for i,counts in [(4,['139776','4096']),(5,['0','131584']),(6,['0','0']),(9,['0','8192'])]:
            assert results[i].split()[3:5]==counts
        assert 'FALLBACK' in gs[3] and 'HEALED_PRIMARY' in gs[4] and 'HEALED_MIRROR' in gs[5]
    if suite=='loss':
        assert single(log,'LOST').split()[0]==str((n-112640-33)*512)
        assert 'FALLBACK' in gs[6] and gs[7].count('HEALED_DATA')==2 and 'HEALED_PRIMARY' in gs[7]
        assert results[7].split()[3:6]==['164352','0','0']
        assert single(log,'CONTENT')=='25856 '+H(bytes(range(256))*101).hex()
        assert [s.split()[0] for s in rows(log,'WORK')]==['0','3584']
        assert rows(log,'WORK')[0].split()[1]==rows(log,'WORK')[1].split()[1]==single(log,'DESKTOP').split()[1]
    if suite=='deny':assert len(set(rows(log,'CONTROL')))==14
    if suite=='power':
        cuts=rows(log,'CUT')
        assert [line.split(' [')[0] for line in cuts]==[
            'front (33792, 1, 16896) (0, 0, 0)','copy (0, 0, 0) (8192, 0, 8192)',
            'payload (8192, 0, 8192) (8192, 1, 0)','copy-root (8192, 1, 0) (139776, 1, 131584)',
            'root (139776, 1, 131584) (139776, 2, 0)','flush (8192, 0, 8192) (8192, 1, 0)',
            'published (139776, 2, 0) (139776, 2, 0)']
        assert 'COMMITTED' in cuts[-1] and not any('COMMITTED' in k for k in cuts[:-1])
        assert rows(log,'NVROOT')==[chain[i].hex()+' '+chain[j].hex() for i,j in [(0,0)]+[(2,2)]*5+[(2,3)]]
    return len(qmp),launched,len(results),denied,gen,round(statistics.median(times),4)

def main(path):
    if not __debug__:raise SystemExit('enable checks')
    total=[0]*5
    component.main()
    print('suite, Q35 sessions, desktop checks, commands, zero-write refusals, commits, median command seconds')
    for suite in CASES:
        values=verify(suite,(path/(suite+'.log')).read_text())
        print('PASS',suite,*values)
        total=[x+y for x,y in zip(total,values)]
    assert 'PASS 1641 409' in (path/'host.log').read_text()
    assert 'PASS 56 TCG' in (path/'prior.log').read_text()
    print('TOTAL',*total)
if __name__=='__main__':main(Path(sys.argv[1]) if sys.argv[1:] else HERE)
