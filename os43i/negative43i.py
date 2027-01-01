"""Reject altered copies of test observations in memory. Does not launch VMs."""
from verify43i import *

def main(folder):
    count=0
    for suite in CASES:
        log=(folder/(suite+'.log')).read_text()
        verify(suite,log)
        changes=[('KVM enabled False','KVM enabled True'),('tpm-tis','missing'),
                 (' 14410 ',' 14411 '),('REPLICATED','UNFLUSHED'),('four verified','one verified'),
                 ('165376 131584','165375 131584'),('PASS private','MISSING private'),
                 (single(log,'VOLUME').split()[1],'0'*64),(rows(log,'RESULT')[-1].split()[7],'1'*64)]
        if suite!='drill':changes.append((rows(log,'COMMIT')[0].split()[3],'2'*64))
        if suite=='power':changes.append(('139776, 1, 131584','139776, 2, 0'))
        if suite=='loss':changes.append(('HEALED_PRIMARY','MISSING_PRIMARY'))
        if suite=='repair':changes.append(('FALLBACK','MISSING'))
        if suite=='home':changes.append(('WORK 3584','WORK 4096'))
        if suite=='deny':changes.append(('deny 0 0','deny 512 0'))
        if suite=='flow':changes.append(('ALLOC 9 2 1 3','ALLOC 9 2 5 3'))
        if suite=='bridge':changes.append(('WORK 0','WORK 512'))
        if suite=='drill':changes.append(('EXTRACTED 138803','EXTRACTED 138804'))
        for old,new in changes:
            assert old in log
            try:verify(suite,log.replace(old,new,1))
            except AssertionError:count+=1
            else:raise AssertionError((suite,old))
        print('REJECTED',suite,len(changes))
    print('PASS',count,'altered observations')

if __name__=='__main__':main(Path(sys.argv[1]) if sys.argv[1:] else HERE)
