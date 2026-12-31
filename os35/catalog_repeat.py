"""Repeat the eight-vCPU catalog boot from independent empty media and TPM state."""
from workloads import *
def main():
    mod,ps=packages()
    baseline=None
    for i in range(3):
        with tempfile.TemporaryDirectory() as state,profile():
            assert m.nv(state,mod)==m.genesis(mod)
            raw=t.run(8,mod,ps,medium('catalog35',ps),'catalog35',{},state)
            if baseline is None:baseline=raw
            assert raw==baseline
    print('PASS three clean 8-vCPU catalog imports with identical disk bytes')
if __name__=='__main__':main()
