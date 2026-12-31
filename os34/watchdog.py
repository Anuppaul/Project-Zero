"""Signed high-register and heap stress, then watchdog and survivor migration."""
from verify import *
sys.path.insert(0,str(HERE.parent/'os33g'))
import stress as old
def profiles():
    mod,ps,_=old.fixtures_for_stress()
    # These three unchanged G workloads require APIC IDs 1, 2 and 3.
    f.CASES['trio']=[(0x27,0x5200+i,i+2) for i in range(3)]
    f.MODES=tuple(f.CASES)
    m.TX.update(seed=old.m.TX['seed'],watchdog=old.m.TX['watchdog'])
    return mod,ps
def validate(g,p,cs,meta,n):
    assert n==4 and [c[26] for c in cs]==[0,97,97,97]
    live,taken,returned,peak,failed,resize=qwords(g,p+MEM,6)
    assert (live,taken,returned,failed,resize)==(33,705,672,0,291)
    pre=[]
    for slot in (2,3,4):
        addr=m.arena(g,p)[slot*32+4]&0xfffff000
        assert qwords(g,addr+88,2)==(slot-1,1)
        pre.append(b.q(g,p,0x374000+256*slot+24))
    assert all(pre) and meta[24]>=2,pre
    print('PASS R8-R15 and 96 heap cycles on APs 1-3, timer preemptions',pre)
def main():
    mod,ps=profiles()
    with tempfile.TemporaryDirectory() as state:
        assert m.nv(state,mod)==m.genesis(mod)
        raw=run(4,mod,ps,m.medium('seed',ps),'seed',{},state)
        run(4,mod,ps,m.medium('trio',ps,raw),'trio',{i+2:f'work000{i}' for i in range(3)},state,stress=validate)
        run(4,mod,ps,m.medium('watchdog',ps,raw),'watchdog',{3:'survive0'},state)
if __name__=='__main__':main()
