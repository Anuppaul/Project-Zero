"""Stop real QEMU at the two sides of NV_Extend, then boot the unchanged banks."""
import tempfile,struct,hashlib
from unittest.mock import patch
from lifecycle_check import m
v=m.v
def main():
    mod,ps=m.fixtures();want={2:'alpha001',3:'beta0001'}
    with tempfile.TemporaryDirectory() as state:
        assert m.nv(state,mod)==m.genesis(mod)
        ready=v.ready;addresses=[]
        def capture(g):
            result=ready(g);addresses.append(result[:2]);return result
        with patch.object(v,'ready',capture):
            old=m.run(mod,ps,m.medium('install',ps),'install',want,state)
        p,base=addresses[0]
        disk=m.medium('advance',ps,old)
        target,cat,ops,flush=m.expected(disk,ps,['keys0002'],mod)
        prev=m.nv(state);new=m.sha(prev+m.sha(cat))
        assert prev==cat[16:48] and new!=prev
        efi,labels=m.image(mod,'advance')
        assert base+labels['report']==p
        print('advance EFI',hashlib.sha256(efi).hexdigest())
        for label,digest,gen in [('before_extend',prev,4),('after_extend',new,5)]:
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
                    assert m.b.q(g,p,m.CAT+8)==4 and m.stats(g)==(ops*512,ops,flush,0)
                    g.proc.kill();assert g.proc.wait(timeout=5)==-9
                    cut=g.disk.read_bytes();g.release();g=None
                finally:
                    if g is not None:g.close()
            assert cut==target and m.nv(state)==digest
            recovery=m.medium('reboot',ps,cut)
            assert recovery[64*512:3400*512]==cut[64*512:3400*512]
            assert m.run(mod,ps,recovery,'reboot',want,state)==recovery
            assert m.nv(state)==digest
            print('PASS SIGKILL',label,'writes',ops,'flushes',flush,'recovered',gen,'NV',digest.hex(),'disk',m.sha(cut).hex(),flush=True)
if __name__=='__main__':main()
