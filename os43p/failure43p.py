"""Fail a primary NVMe flush while Files is saving. No PCIe removal request."""
from primary43p import *
from volatile43 import Cache

def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    proc=subprocess.Popen
    with Cache(m.disk) as cache:
        def launch(args,**kw):
            if '-machine' in args:
                old='file='+str(m.disk)
                assert sum(old in opt for opt in args)==1
                args=[opt.replace(old,'file='+cache.url) for opt in args]
            return proc(args,**kw)
        with patch.object(subprocess,'Popen',launch),primary(m,18,26) as x:
            manual(x)
            press(x,'n','a','ret',mode=12)
            a.put(0,b'a',0,bytes(4096));a.disks(x)
            old=bytes(o.a)
            cache.fail_flush=True
            press(x,'ret',*'safe','ret',mode=12,note=b'File saved')
            a.put(0,b'a',4,b'safe'.ljust(4096,b'\0'))
            data=[x.u(off) for off in (k.FAILURE,k.SWITCHES,k.RETRIES,k.ONLINE,k.MASK,k.LIMIT)]
            print('FAILED_FLUSH',cache.failed,cache.dirty,*data,a.nv.hex(),flush=True)
            assert data==[2,1,1,2,2,26] and cache.failed==1 and cache.dirty==4096
            assert old==m.disk.read_bytes() and (m.path/'replica.img').read_bytes()==o.b
            assert x.g.memory(x.p+k.ROOT,32)==a.nv
            assert press(x,'ret',mode=14)[3]==b'safe'
            press(x,'esc','k',mode=12,note=b'Verified mirror')
    assert user_nv(m)==a.nv
    # Cold boot uses the existing OS partition, with data one generation
    # behind. Only the secondary has a directory matching the TPM.
    with primary(m,18,26) as x:
        assert manual(x)[5]==2 and x.u(k.ONLINE)==2
        assert press(x,'ret',mode=14)[3]==b'safe'
        press(x,'esc','j',mode=12,note=b'Mirror rebuilt')
        assert x.u(k.ONLINE)==3 and x.u(k.LIMIT)==18
        a.disks(x)
        print('STALE_PRIMARY',x.u(k.STEPS),x.u(k.REBUILT),x.u(k.LIMIT),a.nv.hex())
    o.check()
    print('PASS flush error, automatic primary quarantine, surviving commit and cold stale-primary recovery')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
