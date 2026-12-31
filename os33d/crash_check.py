"""Interrupt a live signed-key revocation at storage boundaries and reboot."""
import contextlib,hashlib,struct,importlib.util,time
from pathlib import Path
spec=importlib.util.spec_from_file_location('r33d_tests',Path(__file__).with_name('vm_check.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
v=m.v
def main():
    mod,ps=m.fixtures()
    raw=m.expected(m.medium('revoke',ps),ps,m.TX['install']+m.TX['rotate'])[0]
    target=m.expected(raw,ps,['keys0003'])[0]
    efi,labels=m.image(mod,'revoke')
    def prepare():
        v.c.EFI=efi;v.c.IMG=m.k.disk(efi);v.c.READY=v.READY
    prepare()
    with contextlib.closing(v.Guest(256,False,initial=raw)) as ref:
        magic,p,_,entry=struct.unpack('<8sQQQ',ref.wait())
        base=entry-labels['entry'];assert magic==b'PZLIVE02' and p==base+labels['report']
    for label,writes,flushes,allowed in [('cat_invalidated',1,1,{6}),('cat_body_flushed',9,2,{6}),('cat_seal_written',10,2,{6,7}),('cat_committed',10,3,{7})]:
        prepare();g=v.Guest(256,True,initial=raw)
        try:
            assert 'qXfer:features:read+' in g.remote('qSupported')
            assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
            assert g.remote('?').startswith('T05')
            pc=base+labels[label];assert g.remote(f'Z1,{pc:x},1')=='OK'
            assert g.remote('c').startswith('T05')
            regs=g.regs()
            assert regs['RIP']==pc and regs['CPL']==0 and regs['CR3']==p+0x123000 and regs['R15']==p
            assert m.b.q(g,p,m.CAT+8)==6 and m.b.q(g,p,m.CAT+512+24)==0
            assert min(m.b.hb(g,p,i) for i in (2,3))>0
            assert m.stats(g)==(writes*512,writes,flushes,0),m.stats(g)
            g.proc.kill();assert g.proc.wait(timeout=5)==-9
            cut=g.disk.read_bytes();g.release();g=None
        finally:
            if g is not None:g.close()
        assert cut[:192*512]==raw[:192*512] and cut[201*512:]==raw[201*512:]
        gen,cat=m.snapshot(cut);assert gen in allowed
        if gen==7:assert cut==target
        else:assert cut[192*512:193*512]==bytes(512)
        mode='revoked' if gen==7 else 'reboot'
        want={2:'beta0002'} if gen==7 else {2:'alpha001',3:'beta0002'}
        disk=m.medium(mode,ps,cut)
        assert m.run(mod,ps,disk,mode,want)==disk
        print('PASS SIGKILL',label,'writes',writes,'flushes',flushes,'recovered',gen,'media',hashlib.sha256(cut).hexdigest(),flush=True)
if __name__=='__main__':main()
