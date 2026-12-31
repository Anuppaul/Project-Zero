"""Negative tests in disposable VMs only. Inject a bad preview and an ATA error."""
from check42 import *

@contextlib.contextmanager
def failing_disk(path):
    rule=path/'fault.conf'
    sector=bank_offset(1)//512+17
    rule.write_text('[inject-error]\nevent = "write_aio"\nsector = "%d"\nerrno = "5"\nimmediately = "on"\n'%sector)
    real=subprocess.Popen
    def start(args,**kw):
        if '-machine' in args:
            args=args[:]
            i=next(i for i,x in enumerate(args) if 'id=release,' in x)
            args[i]=args[i].replace('file=','werror=report,rerror=report,file=blkdebug:'+str(rule)+':')
        return real(args,**kw)
    with patch.object(subprocess,'Popen',start):yield

def test(path):
    mod,ps=packages()
    with Service() as srv:
        raw,image,l=prepare(path,1,mod,ps,srv)
        original=(path/'release.img').read_bytes()
        state=str(path/'tpm')
        with failing_disk(path),machine(path,1,raw) as g:
            x=Build(g,*boot(g,path,0),ps,srv)
            preview=x.preview42(initial(image),l,0x5600)
            x.stop()
            addr=x.p+abi.OUT+abi.BANK-1
            assert not g.memory(addr,1)[0]
            g.qtest(f'writeb {addr} 1')
            assert g.memory(addr,1)==b'\1'
            x.start();x.refused()
            assert x.u(abi.B+16)==2 and not counters(g,'release')[0]
            assert (path/'release.img').read_bytes()==original
            print('PASS changed preview detected before disk I/O, zero writes')
            assert x.preview42(initial(image),l,0x5600)==preview
            x.refused()
            assert x.u(abi.B+16)==9
            stats=counters(g,'release')
            assert stats[3] and stats[0]==17*512,stats
            pos=bank_offset(1)
            data=(path/'release.img').read_bytes()
            assert data[:pos]==original[:pos] and data[pos:pos+17*512]==preview[:17*512]
            assert data[pos+17*512:]==original[pos+17*512:]
            print('PASS reported ATA error on sector 18, only 17 inactive sectors changed',stats)
            x.stop()
        assert enroll(state)==anchor42(initial(image))
        with machine(path,1,raw) as g:
            x=Build(g,*boot(g,path,0),ps,srv)
            x.frame();x.stop()
            assert not counters(g,'release')[0]
        assert enroll(state)==anchor42(initial(image))
        print('PASS generation 0 remains bootable after interrupted inactive write')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,profile():test(Path(tmp))
