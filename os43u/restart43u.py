"""Cut a returning primary after the first durable stream, before its directory."""
from primary43u import *
from power43 import arm,reached,cut
from volatile43 import Observed,v
from components43u import build

def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    _,labels,_=build(m.sectors,m.eui,m.pair)
    where=labels['j_restore_next']
    old=bytearray(o.a)
    start=(FIRST+528)*512
    with patch.object(v,'Guest',Observed),primary(m,20,32) as x:
        mount(x)
        x.g.qmp('device_del',id='replacement')
        x.wait(lambda:not members(x) and x.u(k.ONLINE)==2 and ui(x)[1][5]==2,'automatic promotion')
        for row,(name,data) in enumerate([(b'a',b'alpha'),(b'b',b'bravo')]):
            for size in (0,len(data)):
                if size:press(x,'ret',*data.decode(),'ret',mode=12,note=b'File saved')
                else:press(x,'n',name.decode(),'ret',mode=12,note=b'File created')
                a.put(row,name,size,data[:size].ljust(4096,b'\0'))
                assert old==m.disk.read_bytes() and o.b==(m.path/'replica.img').read_bytes()
                assert x.g.memory(x.p+k.ROOT,32)==a.nv
                print('DISKS',a.gen,sha(old),sha(o.b),a.nv.hex(),flush=True)
        assert [a.records[i][1] for i in (0,1)]==[1,2]
        x.stop()
        pc=x.p-labels['report']+where
        arm(x.g,pc)
        insert(m,x,m.disk)
        x.start()
        regs=reached(x.g,pc)
        assert regs['CR3']==x.p+0x123000
        assert x.u(k.STEPS)==x.u(k.REBUILT)==1 and x.u(k.ONLINE)==2
        assert x.u(k.AUTOJOB)==1 and x.u(k.ATTEMPTS)==1
        print('AUTOCUT',x.u(k.STEPS),x.u(k.AUTOJOB),x.u(k.ONLINE),a.nv.hex())
        cut(x.g)
    old[start+4096:start+4101]=b'alpha'
    assert old==m.disk.read_bytes() and user_nv(m)==a.nv
    print('PRIMARY_CUT',where,sha(old),a.nv.hex(),flush=True)
    with primary(m,20,32) as x:
        press(x,'f9','v',mode=12)
        assert joined(x)==[1,1,0,3,3,20,2,2]
        assert press(x,'down','ret')[3]==b'bravo'
        assert x.u(k.STEPS)==x.u(k.REBUILT)==2 and x.u(k.ONLINE)==3
        old[start+8192:start+8197]=b'bravo'
        old[FIRST*512:FIRST*512+SLOT]=a.meta
        assert old==m.disk.read_bytes() and o.b==(m.path/'replica.img').read_bytes()
        print('PRIMARY_RESUME',sha(old),a.nv.hex())
    assert user_nv(m)==a.nv
    with primary(m,20,32) as x:
        assert mount(x)[5]==3
        assert press(x,'ret')[3]==b'alpha'
        assert press(x,'esc','down','ret')[3]==b'bravo'
        press(x,'esc','k',mode=12,note=b'Verified / copies')
        assert old==m.disk.read_bytes() and o.b==(m.path/'replica.img').read_bytes()
        print('PRIMARY_COLD',sha(old),a.nv.hex())
    assert user_nv(m)==a.nv
    print('PASS autonomous primary rebuild interruption, degraded remount, retry and paired cold reads')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
