"""A missing or inconsistent witness must cause the offline audit to fail."""
from verify43l import CASES,HERE,verify,Path,sys,rows
def test(folder):
    total=0
    for case in CASES:
        log=(folder/(case+'.log')).read_text()
        verify(case,log)
        edits=['QMP','PZLIVE02','PASS private','SIGNATURES','SERVICE','PROFILE','DESKTOP','RESIDENT','ORDINARY','COMMIT','RESULT','POLICY','DISKS']
        edits+={'power':['BOUNDARY','PRESERVED','CUT','TPM'],'flow':['SCREEN','LIVE'],
                'edges':['POINTER','REFUSED'],'repair':['DENIED','REPAIRED'],'timeout':['QUARANTINE','DELAYED'],
                'background':['DETACHED','PROJECTED','OVERLAP','TAIL','SCREEN'],'latency':['LARGE','FRAMEKEY','LATENCY','TAIL'],
                'parallel':['PAIR','INTERMEDIATE','DRAINED','REOPEN','SCREEN'],
                'copies':['COPIES','COPYTAIL'],
                'compat':['UPGRADED','LEGACY','GUEST'],
                'queues':['PENDING','INDEPENDENT','CANCELLED'],'rebind':['EDITING','REBOUND','ALLOC'],
                'wide':['FILE64','COLD','SCREEN'],'recovery':['CUT64','SURVIVED','DAMAGE','REPAIRED64'],
                'cancel':['BOUND','CANCEL','INTERRUPTED'],'drill':['ROOT','REFUSED'],'demo':['ROOT','SCREEN','DESK']}[case]
        changed=[log.replace(prefix+' '+rows(log,prefix)[0]+'\n','',1) for prefix in edits]
        if case in ('background','latency'):
            record=rows(log,'ALLOC')[-1].split()
            moved=record[:]
            moved[2]=str(int(record[2])+1)
            changed.append(log.replace('ALLOC '+' '.join(record),'ALLOC '+' '.join(moved),1))
            changed.append(log.replace('DISKS '+rows(log,'DISKS')[-1]+'\n','',1))
        changed.append(log.replace("'tpm-tis'","'missing'",1))
        for prefix in ['RESIDENT','DESKTOP','DISKS']:
            line=rows(log,prefix)[0]
            changed.append(log.replace(line,line[:-1]+str(int(line[-1]=='0')),1))
        for i,m in enumerate(changed):
            assert m!=log
            try:verify(case,m)
            except (AssertionError,ValueError,IndexError):continue
            raise AssertionError((case,i,edits[i] if i<len(edits) else 'modified'))
        total+=len(changed)
        print('REJECTED',case,len(changed))
    print('PASS',total,'altered observations')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    test(Path(sys.argv[1]) if len(sys.argv)>1 else HERE)
