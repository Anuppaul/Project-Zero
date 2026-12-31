"""Rebuild images twice and reconcile VM records, cut points and independent NV values."""
from pathlib import Path
import hashlib,sys,re,struct,statistics
from layout import image,MODES,k
from fixtures import fixtures
HERE=Path(__file__).resolve().parent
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
def main():
    mod,ps=fixtures()
    assert struct.unpack_from('<I',ps['scale003'],20)[0]==16384
    assert struct.unpack_from('<I',ps['badlimit'],20)[0]==16385
    records={}
    for mode in MODES:
        a,la=image(mod,mode);b,lb=image(mod,mode)
        assert a==b and la==lb and mod in a
        assert all(package not in a for package in ps.values())
        assert la['before_extend']<la['after_extend']<la['cat_committed']
        records[mode]=sha(a)
        print('repeat',mode,len(a),records[mode])
    groups={'scaling':'install expand full reuse shrink',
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
    assert records['witness']==records['rollback']
    assert 'advance EFI '+records['advance'] in logs['crash']
    assert 'expand EFI '+records['expand'] in logs['storage']
    cuts=re.findall(r'^PASS SIGKILL (\w+) writes (\d+) flushes (\d+) recovered (\d+) NV (\w+) disk (\w+)$',logs['storage']+logs['crash'],re.M)
    assert [r[0] for r in cuts]==['pkg_flushed','cat_invalidated','cat_body_flushed','cat_seal_written','before_extend','after_extend']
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
    _,regression,_=rows('regression.log','install reboot enumerate rotate revoke revoked reject query keycheck missing replace uninstall restore reboot reboot corrupt closed capacity')
    old_log=(HERE.parent/'os33d/final_vm.log').read_text()
    assert all('boot '+' '.join(row) in old_log for row in regression)
    print('PC completed',len(durations),'median wall seconds',round(statistics.median(durations),3),'min',min(durations),'max',max(durations))
    print('PASS R33-E',len(durations)+1,'completed including Q35,',len(cuts),'interrupted, plus',len(regression),'R33-D regression boots')
if __name__=='__main__':main()
