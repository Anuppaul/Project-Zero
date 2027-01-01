"""A missing or inconsistent witness must cause the offline audit to fail."""
from verify43u import CASES,HERE,verify,Path,sys,rows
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
                'upgrade':['UPGRADE_CUT','ORIGINAL_PAIR','TIERS'],
                'fence':['TIERS','FENCED'],
                'swap':['RETIRED','REPLACED','ROOT','HOTADD','DESK','SCREEN'],
                'tier':['TIERS','REJOIN','DETACHED','TIER_CUT'],
                'fleet':['SELECTED_ROW','LEASE','PENDING','PUBLISH','DRAIN','SATURATED'],
                'sixtyfour':['SELECTED_ROW','LEASE','PENDING','PUBLISH','DRAIN','SATURATED'],
                'spare':['BAY','AUTOMATIC','UNTOUCHED','AUTOSPARE','SPARE_COLD'],
                'restart':['AUTOMATIC','AUTOCUT','PRIMARY_CUT','PRIMARY_RESUME','PRIMARY_COLD'],
                'growth':['UNPAIRED','PHYSICAL','EXTRA_LBA','PORTS','MISSING','DAMAGE','SCREEN'],
                'enroll':['EXPANSION_CUT','ORIGINAL','PHYSICAL'],
                'guard':['EXPANSION_DENIED'],
                'combined':['HOTADD','DESK','ROOT','SCREEN','EXPANDED_PAIR','ADMISSION','SYNCED'],
                'volume':['HOTADD','DESK','ROOT','SCREEN'],
                'pool':['LEASE','PENDING','PUBLISH','DRAIN','SATURATED'],
                'readfault':['FAILED_READ'],
                'active':['AUTOMATIC','ACTIVE_SWITCH','ACTIVE_RETURN','ACTIVE_COLD'],
                'resume':['PRIMARY_CUT','PRIMARY_RESUME','PRIMARY_COLD'],
                'failure':['FAILED_FLUSH','STALE_PRIMARY'],
                'failover':['PRIMARY','SCREEN'],
                'owner':['SYNCED','ROOT','ADMISSION','DESK','SCREEN'],
                'capacity':['CAPACITY','CAP_TAIL'],
                'burst':['LEASE','PENDING','PUBLISH','DRAIN','SATURATED'],
                'extents':['MAP','EXTENDED','RELEASED','LAST_RUN'],
                'resync':['BAY','INTERRUPTED_JOIN','REJOINED'],
                'replacement':['BAY','DEGRADED','REJECT','STALE','REPAIRED','RESTORED','SCREEN'],
                'wave':['GROWING','WAVE','PUBLISH','RETIRED','COLDROW','SCREEN'],
                'scale':['LEASE','PENDING','SATURATED','DRAIN','PUBLISH','REUSED','LEGACY_POOL'],
                'queues':['SPLIT','PENDING','INDEPENDENT','CANCELLED'],'rebind':['EDITING','REBOUND','ALLOC'],
                'wide':['FILE64','COLD','SCREEN'],'recovery':['CUT64','SURVIVED','DAMAGE','REPAIRED64'],
                'cancel':['BOUND','CANCEL','INTERRUPTED'],'drill':['ROOT','REFUSED','BAY'],'demo':['ROOT','SCREEN','DESK']}[case]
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
        if case in ('scale','mixed','queues','burst','pool','sixtyfour','fleet'):
            alter('PENDING',1,4,rows(log,'PENDING')[0].split()[4])
            alter('PENDING',0,-1,rows(log,'PENDING')[0].split()[-2])
        if case in ('scale','wave','burst','pool','sixtyfour','fleet'):
            alter('PUBLISH',2,-1,rows(log,'PUBLISH')[1].split()[-1])
        if case in ('growth','enroll'):
            alter('PHYSICAL',1,2)
            alter('PHYSICAL',-1,3,'0'*64)
        if case=='upgrade':
            alter('UPGRADE_CUT',0,1,'0'*64)
            alter('ORIGINAL_PAIR',0,3,'0'*64)
            alter('TIERS',-1,6,'0'*64)
        if case=='fence':
            alter('FENCED',3,2,'0'*64)
            alter('TIERS',1,2)
        if case=='swap':
            alter('REPLACED',1,1)
            alter('RETIRED',0,1,'0'*64)
            alter('ROOT',2,0,'0'*64)
        if case=='tier':
            alter('TIER_CUT',0,1,'0'*64)
            alter('TIERS',-1,6,'0'*64)
            alter('REJOIN',-1,5)
            alter('REJOIN',2,2)
            alter('DETACHED',-1,0)
        if case=='fleet':
            alter('PENDING',95,0,'64')
            alter('LEASE',94,3,str((1<<64)-2))
            alter('PUBLISH',93,2)
        if case in ('sixtyfour','fleet'):
            alter('SELECTED_ROW',5,1)
            alter('SATURATED',0,2,str((1<<63)-1))
            alter('PENDING',63,0,'32')
            alter('LEASE',62,4,str((1<<32)-2))
            alter('DRAIN',0,3)
        if case=='spare':alter('BAY',-1,3)
        if case=='growth':alter('EXTRA_LBA',0,1)
        if case=='enroll':alter('EXPANSION_CUT',0,0)
        if case in ('spare','restart'):alter('AUTOMATIC',-1,1)
        if case=='guard':alter('EXPANSION_DENIED',2,4,'0'*64)
        if case in ('volume','combined'):alter('HOTADD',0,0)
        if case=='combined':alter('EXPANDED_PAIR',1,1)
        if case=='wave':
            alter('WAVE',1,6,rows(log,'WAVE')[0].split()[6])
        if case=='mixed':
            alter('PLANNED',3,5,'3')
            alter('ASYMMETRIC',0,0,'8')
        if case=='active':
            alter('ACTIVE_SWITCH',0,1,'0')
            alter('ACTIVE_RETURN',0,0)
        if case=='readfault':alter('FAILED_READ',0,4)
        if case in ('resume','restart'):
            alter('PRIMARY_CUT',0,0)
            alter('PRIMARY_RESUME',0,0,'0'*64)
        if case=='restart':
            mounts=[s for s in rows(log,'FILES') if s.startswith('f9,v ')]
            changed.append(log.replace(mounts[1],"f9,v 12 (5, 0, 0, 16, 2, 3, 2, 5, 0) b'Mounted / TPM verified' b''",1))
        if case=='failure':alter('FAILED_FLUSH',0,3)
        if case=='failover':
            alter('PRIMARY',1,3)
            alter('PRIMARY',5,7)
            alter('PRIMARY',6,4)
        if case=='capacity':alter('CAPACITY',1,2)
        if case=='owner':alter('ADMISSION',0,1)
        if case in ('burst','pool','sixtyfour','fleet'):
            for line in [s for s in rows(log,'FILES') if s.startswith('ret 14 ')][-2:]:
                changed.append(log.replace(line,line.replace(', 0)',', 1)'),1))
        if case=='extents':
            alter('EXTENDED',0,4)
            alter('LAST_RUN',0,0)
        if case=='replacement':
            alter('BAY',7,-1)
            alter('BAY',7,4)
            alter('REJECT',1,1,'0'*64)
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
