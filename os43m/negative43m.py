"""A missing or inconsistent witness must cause the offline audit to fail."""
from verify43m import CASES,HERE,verify,Path,sys,rows
def test(folder):
    total=0
    for case in CASES:
        log=(folder/(case+'.log')).read_text()
        verify(case,log)
        edits=['QMP','PZLIVE02','PASS private','SIGNATURES','SERVICE','PROFILE','DESKTOP','RESIDENT','ORDINARY','CONTROLLERS','COMMIT','RESULT','POLICY','DISKS']
        edits+={'power':['BOUNDARY','PRESERVED','CUT','TPM'],'flow':['SCREEN','LIVE'],
                'edges':['POINTER','REFUSED'],'repair':['DENIED','REPAIRED'],'timeout':['QUARANTINE','DELAYED'],
                'background':['DETACHED','PROJECTED','OVERLAP','TAIL','SCREEN'],'latency':['LARGE','FRAMEKEY','LATENCY','TAIL'],
                'parallel':['PAIR','INTERMEDIATE','DRAINED','REOPEN','SCREEN'],
                'copies':['COPIES','COPYTAIL'],
                'compat':['UPGRADED','LEGACY','GUEST'],
                'fragment':['EXTENT','HEALED','SCATTERCOLD','RECLAIM'],
                'mixed':['PLANNED','PENDING','ASYMMETRIC','MIXED','MIXEDCOLD'],
                'wave':['GROWING','WAVE','PUBLISH','RETIRED','COLDROW','SCREEN'],
                'scale':['LEASE','PENDING','SATURATED','DRAIN','PUBLISH','REUSED','LEGACY_POOL'],
                'queues':['SPLIT','PENDING','INDEPENDENT','CANCELLED'],'rebind':['EDITING','REBOUND','ALLOC'],
                'wide':['FILE64','COLD','SCREEN'],'recovery':['CUT64','SURVIVED','DAMAGE','REPAIRED64'],
                'cancel':['BOUND','CANCEL','INTERRUPTED'],'drill':['ROOT','REFUSED'],'demo':['ROOT','SCREEN','DESK']}[case]
        changed=[log.replace(prefix+' '+rows(log,prefix)[0]+'\n','',1) for prefix in edits]
        if case in ('background','latency'):
            record=rows(log,'ALLOC')[-1].split()
            moved=record[:]
            moved[2]=str(int(record[2])+1)
            changed.append(log.replace('ALLOC '+' '.join(record),'ALLOC '+' '.join(moved),1))
            changed.append(log.replace('DISKS '+rows(log,'DISKS')[-1]+'\n','',1))
        # Preserve row counts while changing queue ownership, physical
        # mapping, the root or a sample of progress for one worker.
        def alter(label,row,index,value=None):
            orig=rows(log,label)[row]
            fields=orig.split()
            fields[index]=str(int(fields[index])+1) if value is None else value
            changed.append(log.replace(label+' '+orig+'\n',label+' '+' '.join(fields)+'\n',1))
        if case in ('scale','mixed','queues'):
            alter('PENDING',1,4,rows(log,'PENDING')[0].split()[4])
            alter('PENDING',0,-1,rows(log,'PENDING')[0].split()[-2])
        if case in ('scale','wave'):
            alter('PUBLISH',2,-1,rows(log,'PUBLISH')[1].split()[-1])
        if case=='wave':
            alter('WAVE',1,6,rows(log,'WAVE')[0].split()[6])
        if case=='mixed':
            alter('PLANNED',3,5,'3')
            alter('ASYMMETRIC',0,0,'8')
        if case=='fragment':
            alter('HEALED',0,1,'4096')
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
