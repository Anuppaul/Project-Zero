"""Exercise data-before-seal ordering and an exact-media retry, using QEMU breakpoints."""
import tempfile
from unittest.mock import patch
from lifecycle_check import m
v=m.v
def main():
    mod,ps=m.fixtures()
    with tempfile.TemporaryDirectory() as state:
        assert m.nv(state,mod)==m.genesis(mod)
        ready=v.ready;addresses=[]
        def capture(g):
            result=ready(g);addresses.append(result[:2]);return result
        with patch.object(v,'ready',capture):
            first=m.run(mod,ps,m.medium('install',ps),'install',{2:'alpha001',3:'beta0001'},state)
        p,base=addresses[0]
        disk=m.medium('expand',ps,first)
        gen,old=m.snapshot(disk);anchored=m.nv(state)
        assert gen==4 and anchored==m.sha(old[16:48]+m.sha(old))
        target,cat,_,_=m.expected(disk,ps,['scale001'],mod)
        efi,labels=m.image(mod,'expand')
        assert base+labels['report']==p
        print('expand EFI',m.sha(efi).hex())
        candidate=bytearray(disk)
        start=(256+3*290)*512
        candidate[start:start+145*512]=ps['scale001']
        seal=192*512
        for label,writes,flush in [('pkg_flushed',145,1),('cat_invalidated',146,2),('cat_body_flushed',156,3),('cat_seal_written',157,3)]:
            v.c.EFI=efi;v.c.IMG=m.k.disk(efi);v.c.READY=v.READY
            with m.attach(state):
                g=v.Guest(256,True,initial=disk)
                try:
                    assert 'qXfer:features:read+' in g.remote('qSupported')
                    assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
                    assert g.remote('?').startswith('T05')
                    pc=base+labels[label];assert g.remote(f'Z1,{pc:x},1')=='OK'
                    assert g.remote('c').startswith('T05')
                    regs=g.regs()
                    assert regs['RIP']==pc and regs['CPL']==0 and regs['CR3']==p+0x123000 and regs['R15']==p
                    assert g.memory(p+m.CAT,5120)==old
                    assert m.stats(g)==(writes*512,writes,flush,0),m.stats(g)
                    g.proc.kill();assert g.proc.wait(timeout=5)==-9
                    cut=g.disk.read_bytes();g.release();g=None
                finally:
                    if g is not None:g.close()
            if label=='cat_invalidated':candidate[seal:seal+512]=bytes(512)
            if label=='cat_body_flushed':candidate[seal+512:seal+11*512]=cat
            assert cut==candidate or (label=='cat_seal_written' and cut==target)
            assert m.nv(state)==anchored
            recovery=m.medium('reboot',ps,cut)
            assert recovery[64*512:9600*512]==cut[64*512:9600*512]
            assert m.run(mod,ps,recovery,'reboot',{2:'alpha001',3:'beta0001'},state)==recovery
            assert m.nv(state)==anchored
            print('PASS SIGKILL',label,'writes',writes,'flushes',flush,'recovered',gen,'NV',anchored.hex(),'disk',m.sha(cut).hex(),flush=True)
        # Retry on the exact last cut image. Compute expected bytes from the
        # prior committed catalog, independently of any unextended candidate.
        final,cat,_,_=m.expected(disk,ps,m.TX['expand'],mod)
        expected=m.expected
        def from_active(source,packages,ops,key):
            assert source==cut and packages is ps and ops==m.TX['expand'] and key==mod
            return expected(disk,packages,ops,key)
        with patch.object(m,'expected',from_active):
            assert m.run(mod,ps,cut,'expand',{},state)==final
        assert m.nv(state)==m.sha(cat[16:48]+m.sha(cat))
        print('PASS identical EFI and crash disk retry, generation 8, four extensions')
if __name__=='__main__':main()
