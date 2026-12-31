"""Actual QEMU process loss at native registry transaction boundaries."""
import contextlib,hashlib,struct,time
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("r33c_check_external",Path(__file__).with_name("vm_check.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
b,v,k,image,fixtures,stage,written,run,row,P,S,REG,boot_packages=(getattr(m,n) for n in "b v k image fixtures stage written run row P S REG boot_packages".split())
def stats(g):
    d={x.get('device'):x['stats'] for x in g.qmp('query-blockstats')}
    assert d['ide0-hd0']['wr_bytes']==0
    return tuple(d['ide1-hd0'][n] for n in ('wr_bytes','wr_operations','flush_operations','failed_wr_operations'))
def main():
    mod,ps=fixtures()
    raw=b.r.a.volume(b.r.a.files(boot_packages('upgrade'),(0,1)))
    # Independent starting record oracle; normal VM suite separately proves
    # the native installer creates these exact committed bytes.
    raw=written(written(raw,0,1,ps['a2']),1,1,ps['b3'])
    raw=stage(raw,'upgrade',ps,'a3')
    efi,labels=image(mod,'upgrade');v.c.EFI=efi;v.c.IMG=k.disk(efi);v.c.READY=v.READY
    with contextlib.closing(v.Guest(256,False,initial=raw)) as g:
        magic,p,_,entry=struct.unpack('<8sQQQ',g.wait());assert magic==b'PZLIVE02'
        base=entry-labels['entry'];assert p==base+labels['report']
    for label,writes,flushes,allowed in [('reg_invalidated_0',1,1,(1,)),('reg_body_first_0',2,1,(1,)),('reg_body_flushed_0',10,2,(1,)),('reg_commit_written_0',11,2,(1,2)),('reg_committed_0',11,3,(2,))]:
        t=time.monotonic();v.c.EFI=efi;v.c.IMG=k.disk(efi);v.c.READY=v.READY
        g=v.Guest(256,True,initial=raw)
        try:
            assert 'qXfer:features:read+' in g.remote('qSupported')
            assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
            assert g.remote('?').startswith('T05')
            pc=base+labels[label];assert g.remote(f'Z1,{pc:x},1')=='OK'
            assert g.remote('c').startswith('T05')
            assert g.remote(f'z1,{pc:x},1')=='OK'
            regs=g.regs();assert regs['RIP']==pc and regs['CPL']==0 and regs['CR3']==p+0x123000 and regs['R15']==p
            assert row(g,p,0)[:5]==(1,2,5,4096,1)
            assert g.memory(p+REG+0x5000,4608)==ps['a3']
            actual=stats(g);assert actual==(writes*S,writes,flushes,0),actual
            g.proc.kill();assert g.proc.wait(timeout=5)==-9
            cut=g.disk.read_bytes();g.release();g=None
        finally:
            if g is not None:g.close()
        start=80*S;end=90*S
        assert cut[:start]==raw[:start] and cut[end:]==raw[end:]
        new=written(raw,0,2,ps['a3'])
        gen=2 if cut==new else 1
        assert gen in allowed
        if gen==1:assert cut[start:start+S]==bytes(S)
        recovered=stage(cut,'launch',ps)
        run(mod,ps,recovered,'launch',{2:'a3' if gen==2 else 'a2',3:'b3'})
        print('PASS actual QEMU SIGKILL',label,'writes',writes,'flushes',flushes,'recovered generation',gen,'cut SHA256',hashlib.sha256(cut).hexdigest(),f'{time.monotonic()-t:.3f}s',flush=True)
if __name__=='__main__':main()
