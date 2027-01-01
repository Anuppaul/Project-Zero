"""Admit a legacy extent, upgrade it and verify old maintenance fails closed."""
from lab43u import *
def test(m):
    o=Model(m);o.execute('format');o.execute('put',b'one',b'legacy')
    a=Audit(o)
    a.gen=o.gen
    raw=b'legacy'.ljust(4096,b'\0')
    a.records[0]=(b'one',0,1,6,0,hashlib.sha256(raw).digest())
    with live(m) as x:
        mount(x);visible(x,o)
        assert press(x,'ret')[3]==b'legacy'
        press(x,'esc','s',*str(1<<32),'ret',mode=12)
        assert sizes(x)[0]==1<<32
        a.put(0,b'one',1<<32,raw,1)
        a.disks(x)
        print('UPGRADED',a.gen,a.meta[32:40].decode(),a.nv.hex())
    o.check()
    for op,args in [('list',()),('put',(b'one',b'short'))]:
        o.execute(op,*args,deny=True)
    with live(m) as x:
        mount(x);a.disks(x)
        assert press(x,'ret')[3].startswith(b'6C6567616379')
        assert press(x,'f7')[3]==b'00'*64 and sizes(x)==(1<<32,(1<<32)-64)
        print('LEGACY',*sizes(x),a.nv.hex())
    o.check()
    print('PASS old record promotion, legacy read and write refusal, unchanged wide data')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
