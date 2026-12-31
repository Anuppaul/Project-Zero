"""Retire an AP task on key revocation, then check the persistent policy on reboot."""
from verify import *
def main():
    mod,ps=m.fixtures()
    pair={2:'alpha001',3:'beta0002'}
    steps=[('install',two),('rotate',pair),('revoke',{3:'beta0002'}),('revoked',{2:'beta0002'})]
    with tempfile.TemporaryDirectory() as state:
        assert m.nv(state,mod)==m.genesis(mod)
        raw=None
        for mode,want in steps:
            raw=run(4,mod,ps,m.medium(mode,ps,raw),mode,want,state)
if __name__=='__main__':main()
