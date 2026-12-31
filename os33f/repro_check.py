"""Rebuild images twice and reconcile VM records, cut points and independent NV values."""
from pathlib import Path
import hashlib,json,sys,re,struct,statistics
from layout import image,MODES,k
from fixtures import fixtures
HERE=Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError('Verification requires Python assertions')
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(file,expected):
    text=(HERE/file).read_text()
    assert 'Traceback' not in text and 'DEBUG' not in text
    boots=re.findall(r'^boot (\w+) (\d+) ([0-9a-f]{64})$',text,re.M)
    passed=re.findall(r'^PASS (\w+) \{.*?\} ([0-9a-f]{64}) ([0-9.]+)s$',text,re.M)
    assert [n for n,_,_ in boots]==[n for n,_,_ in passed]==expected.split(),file
    assert text.count('QMP bytes/ops/flush/errors ')==len(boots)
    print(file,len(boots),'completed boots')
    return text,boots,passed
def regression_checks(groups):
    """Compare current R33-E boots against the pinned predecessor in order."""
    parent=HERE.parent/'os33e'
    manifest={line.split()[1]:line.split()[0] for line in (parent/'SHA256SUMS').read_text().splitlines()}
    counts={'scaling':5,'lifecycle':14,'replay':10,'storage':6,'crash':3,'q35':1}
    evidence=('QMP bytes/ops/flush/errors ', 'NV ', 'Manager launch result ',
              'TPM permanent state verified ', 'PASS SIGKILL ', 'PASS identical EFI ',
              'Q35 raw EFI ', 'PASS enrolled Q35/SMM ', 'PASS exact older disk ',
              'PASS erased catalog ', 'PASS re-sealed different ', 'PASS independently valid ',
              'PASS missing device', 'PASS unprovisioned NV')
    def records(text):
        return [line for line in text.splitlines() if line.startswith(evidence)]
    total=stops=0
    for name,count in counts.items():
        file='regression.log' if name=='scaling' else 'regression_'+name+'.log'
        old=parent/(name+'.log')
        assert sha(old.read_bytes())==manifest[old.name],old
        baseline=old.read_text()
        sequence={'scaling':'install expand full reuse shrink','q35':'install'}.get(name,groups.get(name))
        text,boots,passed=rows(file,sequence)
        prior=re.findall(r'^boot (\w+) (\d+) ([0-9a-f]{64})$',baseline,re.M)
        results=re.findall(r'^PASS (\w+) (\{.*?\}) ([0-9a-f]{64}) [0-9.]+s$',baseline,re.M)
        actual=re.findall(r'^PASS (\w+) (\{.*?\}) ([0-9a-f]{64}) [0-9.]+s$',text,re.M)
        assert len(boots)==len(prior)==len(actual)==count and actual==results,file
        assert records(text)==records(baseline),file
        if name=='q35':
            assert boots[0][:2]==prior[0][:2]
            assert 'Disposable signed EFI SHA256 '+boots[0][2] in text
            assert 'PASS enrolled Q35/SMM' in text
        else:
            assert boots==prior,file
        assert text.count('PASS SIGKILL ')=={'storage':4,'crash':2}.get(name,0)
        total+=len(passed)
        stops+=text.count('PASS SIGKILL ')
    print('R33-E matched ordered application sets, disk hashes, QMP counters, NV records and recovery points')
    return total,stops

def main():
    mod,ps=fixtures()
    assert struct.unpack_from('<I',ps['scale011'],20)[0]==65536
    assert struct.unpack_from('<I',ps['badlimit'],20)[0]==65537
    heap_root=bytes.fromhex(json.loads((HERE/'heap.json').read_text())['keys'][0])
    records={}
    for mode in MODES:
        root=heap_root if mode in ('heap_limit','churn') else mod
        a,la=image(root,mode);b,lb=image(root,mode)
        assert a==b and la==lb and root in a
        assert all(package not in a for package in ps.values())
        assert la['before_extend']<la['after_extend']<la['cat_committed']
        records[mode]=sha(a)
        print('repeat',mode,len(a),records[mode])
    groups={'scaling':'install pressure expand more last full reuse shrink fault',
            'heap':'heap_limit churn',
            'lifecycle':'install enumerate oversize rotate revoke revoked reject query keycheck missing replace uninstall restore corrupt',
            'replay':'install witness advance rollback rollback rollback samebody reboot rollback rollback',
            'crash':'install reboot reboot',
            'storage':'install reboot reboot reboot reboot expand'}
    logs={};durations=[]
    for name,sequence in groups.items():
        text,boots,passed=rows(name+'.log',sequence)
        assert all(records[mode]==digest for mode,ram,digest in boots)
        logs[name]=text;durations.extend(float(x[2]) for x in passed)
        if name=='replay':
            assert boots[1][2]==boots[3][2] and passed[1][1]==passed[3][1]
            assert re.findall(r'^Manager launch result (-?\d+)$',text,re.M)==['2']+['-5']*5
            for phrase in ('exact older disk','erased catalog','re-sealed different','independently valid same-header','missing device','unprovisioned NV'):
                assert 'PASS '+phrase in text
    assert re.findall(r'^PASS heap cycles 32 exact allocator counters (.+)$',logs['heap'],re.M)==[
        '(11, 139, 128, 13, 32, 97)','(11, 235, 224, 16, 0, 97)']
    assert 'PASS retired slot 3 after heap read fault [(3, 14, 4, 549755920384)]' in logs['scaling']
    bounds={'full':'16 16 0xffff','reuse':'16 16 0xffff','shrink':'2 16 0x3',
            'pressure':'3 3 0x7','fault':'3 4 0x7'}
    for n in ('full','shrink','reuse','pressure','fault'):
        group=logs['scaling'].split('\nboot '+n+' ')[1].split('\nPASS '+n+' ')[0]
        assert re.findall(r'^Bound, peak, active mask (.+)$',group,re.M)==[bounds[n]]
        numbers=re.search(r'frame map exact, active/taken/returned/peak/refused/resizes (.+)',group)
        active,taken,returned,peak,denied,resize=map(int,numbers[1].split())
        assert active==taken-returned and peak>=active and denied==int(n=='pressure')
        if n=='shrink':assert active==0 and taken==returned==437 and peak==293
        if n=='full':assert active==sum(10+(struct.unpack_from('<I',ps[x],20)[0]+4095)//4096 for x in ['alpha001','beta0001','gamma001']+[f'scale{i:03d}' for i in range(1,12)])
        print('verified',n,'frames live',active,'peak',peak,'returned',returned)
    assert records['witness']==records['rollback']
    assert 'advance EFI '+records['advance'] in logs['crash']
    assert 'expand EFI '+records['expand'] in logs['storage']
    cuts=re.findall(r'^PASS SIGKILL (\w+) writes (\d+) flushes (\d+) recovered (\d+) NV (\w+) disk (\w+)$',logs['storage']+logs['crash'],re.M)
    assert [r[0] for r in cuts]==['pkg_flushed','cat_invalidated','cat_body_flushed','cat_seal_written','before_extend','after_extend']
    assert [int(r[1]) for r in cuts]==[145,146,156,157,12,12]
    assert [r[3] for r in cuts]==['4']*5+['5']
    assert len(set(r[4] for r in cuts[:5]))==1 and cuts[4][4]!=cuts[5][4]
    assert cuts[4][5]==cuts[5][5]
    for _,_,_,gen,nv,_ in cuts:assert 'NV '+gen+' '+nv in logs['replay']
    assert 'PASS identical EFI and crash disk retry' in logs['storage']
    print('cut points',len(cuts),'same durable policy disk, two distinct NV states verified')
    text,boots,passed=rows('q35.log','install')
    sys.path.insert(0,str(HERE.parent/'os31o'))
    import pci_q35
    old=k.discovery.emit
    try:
        k.discovery.emit=pci_q35.emit
        q35=image(mod,'install')[0]
        assert q35==image(mod,'install')[0]
    finally:k.discovery.emit=old
    assert f'Q35 raw EFI {len(q35)} {sha(q35)}' in text
    assert 'Disposable signed EFI SHA256 '+boots[0][2] in text and 'PASS enrolled Q35/SMM' in text
    regression,prior_stops=regression_checks(groups)
    print('PC completed',len(durations),'median wall seconds',round(statistics.median(durations),3),'min',min(durations),'max',max(durations))
    print('PASS R33-F',len(durations)+1,'completed including Q35,',len(cuts),'interrupted, plus',regression,'R33-E regression boots and',prior_stops,'R33-E interruptions')
if __name__=='__main__':main()
