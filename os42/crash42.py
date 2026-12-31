"""Stop at native publication boundaries, then cold boot the exact same media."""
from check42 import *
from crash40 import Observed

def cut(path,raw,srv,l,ps,point):
    old=(path/'release.img').read_bytes()
    with patch.object(v,'Guest',Observed),machine(path,1,raw) as g:
        p,bounds=boot(g,path,0,0)
        x=Build(g,p,bounds,ps,srv)
        x.key('down')
        slot=x.preview42(bank(old,0),l,0x5601)
        x.stop()
        pc=p-l['report']+l[point]
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        assert g.remote(f'Z1,{pc:x},1')=='OK'
        x.start();x.send('f6',True)
        end=time.monotonic()+45
        while g.qmp('query-status')['running']:
            assert time.monotonic()<end
            time.sleep(.02)
        regs=g.regs()
        assert regs['RIP']==pc and regs['CPL']==0 and regs['CR3']==p+0x123000
        assert x.u(abi.B+16)==14
        writes=counters(g,'release')
        assert writes[0]==abi.BANK and writes[2] and not writes[3]
        g.proc.kill();assert g.proc.wait(timeout=6)==-9
        assert g.disk.read_bytes()==raw
        compare(path,old,slot,1)
        print('SIGKILL',point,'RVA',hex(l[point]),'primary',writes,flush=True)
        return slot

def reject(path,raw,data,reason):
    (path/'release.img').write_bytes(data)
    (path/'serial.log').unlink(missing_ok=True)
    with machine(path,1,raw) as g:
        end=time.monotonic()+60
        while b'PZREL:FAIL' not in (path/'serial.log').read_bytes():
            assert time.monotonic()<end and not g.log.read_bytes()
            time.sleep(.05)
        serial=(path/'serial.log').read_bytes()
        assert b'PZREL:TARGET' in serial and b'PZREL:SUCCESS' not in serial
        assert not g.log.read_bytes() and not counters(g,'release')[0]
        print('PASS rejected',reason,'before LoadImage, no resident or writes',flush=True)
def test(path):
    mod,ps=packages()
    with Service() as srv:
        raw,image,l=prepare(path,1,mod,ps,srv)
        state=str(path/'tpm')
        original=(path/'release.img').read_bytes()
        first=cut(path,raw,srv,l,ps,'db_before_extend')
        assert enroll(state)==anchor42(initial(image))
        print('PASS still anchored to generation 0 with a complete uncommitted bank')
        second=cut(path,raw,srv,l,ps,'db_after_extend')
        assert second==first and enroll(state)==anchor42(first)
        print('PASS cold recovery to 0, identical rebuild, publication now selects generation 1')
        committed=(path/'release.img').read_bytes()
        reject(path,raw,original,'pre-install disk replay')
        for pos,name in [(1536,'changed RX'),(abi.BANK-1,'changed padding')]:
            bad=bytearray(committed)
            bad[bank_offset(1)+pos]^=1
            reject(path,raw,bad,name)
        (path/'release.img').write_bytes(committed)
        with machine(path,1,raw) as g:
            p,bounds=boot(g,path,0,1)
            x=Build(g,p,bounds,ps,srv)
            x.shortcut(1);x.frame();x.stop()
            assert not counters(g,'release')[0]
        assert enroll(state)==anchor42(first) and m.nv(state)==Oracle(raw).digest()
        print('PASS restored exact committed pair, cold generation 1, F8 Goals, both indices')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,profile():test(Path(tmp))
