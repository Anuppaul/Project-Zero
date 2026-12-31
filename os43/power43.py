"""Kill disposable QEMU processes at the actual guest PCs. Never change registers."""
from lab43 import *
from crash40 import Observed

def arm(g,pc):
    assert 'qXfer:features:read+' in g.remote('qSupported')
    assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
    assert g.remote('?').startswith('T05')
    assert g.remote(f'Z1,{pc:x},1')=='OK'

def reached(g,pc):
    deadline=time.monotonic()+65
    while g.qmp('query-status')['running']:
        assert time.monotonic()<deadline
        time.sleep(.01)
    regs=g.regs()
    assert regs['RIP']==pc and regs['CPL']==0,regs
    return regs

def cut(g):
    g.proc.kill()
    assert g.proc.wait(timeout=5)==-9

def exercise(path):
    mod,ps=packages()
    with Service() as srv:
        raw,img,l=init(path,1,mod,ps,srv)
        current=initial(img)
        state=str(path/'tpm')
        previous=None
        for point,writes in [('mirror_compare',(0,1)),('primary_write',(0,1)),
                ('db_before_extend',(1,1)),('db_after_extend',(1,1))]:
            with patch.object(v,'Guest',Observed),vm(path,1,raw) as g:
                p,bounds=boot(g,path,0,0)
                x=Build(g,p,bounds,ps,srv)
                x.key('down');slot=x.preview42(current,l,0x5601)
                assert previous is None or previous==slot
                previous=slot
                x.stop();pc=p-l['report']+l[point]
                arm(g,pc);x.start();x.send('f6',True)
                regs=reached(g,pc)
                assert regs['CR3']==p+0x123000
                for drive,count in zip(('release','rescue'),writes):
                    stats=counters(g,drive)
                    assert stats==(count*abi.BANK,count*3072,count+int(drive=="release"),0),stats
                cut(g)
                assert g.disk.read_bytes()==raw
            for disk,count in zip(('release','rescue'),writes):
                data=(path/(disk+'.img')).read_bytes()
                assert bank(data,0)==current
                if count:assert bank(data,1)==slot
            published=point=='db_after_extend'
            assert enroll(state)==anchor42(slot if published else current)
            print('PASS SIGKILL',point,'RVA',hex(l[point]),'writes',writes,'generation',int(published),flush=True)
        # Simulate loss of all unprotected primary data after publication.
        drive=path/'release.img'
        good=drive.read_bytes()
        damage=bytearray(good)
        pos=bank_offset(1)
        damage[pos:pos+abi.BANK]=bytes(abi.BANK)
        drive.write_bytes(damage)
        with vm(path,1,raw) as g:
            p,bounds=boot(g,path,0,1)
            assert b'PZ43:RESTORED' in serial(path) and drive.read_bytes()==good
            x=Build(g,p,bounds,ps,srv);x.shortcut(1);x.frame();x.stop()
            assert counters(g,'release')[0]==abi.BANK and counters(g,'rescue')[0]==0
        assert enroll(state)==anchor42(slot) and m.nv(state)==Oracle(raw).digest()
        print('PASS post-commit loss of entire new primary bank, cold repair and F8 Goals')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td,profile():exercise(Path(td))
