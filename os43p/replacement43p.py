"""Remove a real PCIe endpoint and attach replacement drives while Files runs."""
from lab43p import *
from contextlib import contextmanager
from repair43i import flip

def serial(m):return f'PZRN{m.eui:016X}'

@contextmanager
def bay(m,replacement=None):
    orig=subprocess.Popen
    def attach(args,**kw):
        if '-machine' in args:
            args=list(args)
            idx=next(i for i,v in enumerate(args) if v.startswith('nvme,id=copyctl,'))
            args[idx]=args[idx].replace('addr=0c','bus=dock,addr=00')
            if replacement:
                args[idx]=f'nvme,id=copyctl,bus=dock,addr=00,serial={serial(m)},drive=replica,max_ioqpairs=12'
                ns=next(i for i,v in enumerate(args) if v.startswith('nvme-ns,bus=copyctl'))
                del args[ns-1:ns+1]
                args=[v.replace(str(m.path/'replica.img'),str(replacement)) for v in args]
            args[idx-1:idx-1]=['-global','ICH9-LPC.acpi-pci-hotplug-with-bridge-support=off',
               '-device','pcie-root-port,id=dock,addr=0c,chassis=12,slot=12,mem-reserve=2M']
        return orig(args,**kw)
    with patch.object(subprocess,'Popen',attach),live(m,depth=16) as x:yield x

def device(x):
    return next(i for i in x.g.qmp('query-pci')[0]['devices'] if i['slot']==12)['pci_bridge'].get('devices',[])

def trace(x,where):
    members=device(x)
    assert len(members)<=1
    if members:
        target=members[0]
        assert (target['bus'],target['slot'],target['class_info']['class'])==(1,0,264)
        ident,bar=target['qdev_id'],target['regions'][0]['address']
    else:ident,bar='empty',0
    print('BAY',where,ident,bar,x.u(k.ONLINE),x.u(k.LIMIT),x.u(k.MASK),x.g.proc.pid,flush=True)
    return ident

def eject(x,ident):
    x.g.qmp('device_del',id=ident)
    press(x,'d',mode=12,note=b'Degraded')
    x.wait(lambda:not device(x),'physical removal')
    assert trace(x,'eject')=='empty' and x.u(k.ONLINE)==1 and x.u(k.LIMIT)==16

def insert(m,x,name,valid=True,dirty=False):
    path=m.path/(name+'.img')
    with path.open('xb') as f:
        f.truncate((m.sectors-33-FIRST+8)*512)
        if dirty:f.seek(-1,2);f.write(b'X')
    x.g.qmp('blockdev-add',driver='raw',file=dict(driver='file',filename=str(path)),**{'node-name':name+'blk'})
    x.g.qmp('device_add',driver='nvme',id=name,serial=serial(m) if valid else 'WRONG-DISK',
            drive=name+'blk',bus='dock',addr='00',max_ioqpairs=12)
    assert trace(x,'insert')==name
    return path

def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    def compare(x,path):
        assert x.g.memory(x.p+k.M,SLOT)==a.meta
        assert x.g.memory(x.p+k.ROOT,32)==a.nv
        assert m.disk.read_bytes()==o.a and path.read_bytes()==o.b
        print('DISKS',a.gen,sha(o.a),sha(o.b),a.nv.hex(),flush=True)
    def put(data):a.put(0,b'a',len(data),data.ljust(4096,b'\0'))
    with bay(m) as x:
        manual(x)
        assert trace(x,'original')=='copyctl'
        press(x,'n','a','ret',mode=12);put(b'');a.disks(x)
        press(x,'ret','h','i','ret',mode=12);put(b'hi');a.disks(x)
        old=bytes(o.b)
        eject(x,'copyctl')
        press(x,'ret','x','ret',mode=12);put(b'hix')
        assert m.disk.read_bytes()==o.a and (m.path/'replica.img').read_bytes()==old
        assert x.g.memory(x.p+k.ROOT,32)==a.nv
        assert press(x,'ret')[3]==b'hix'
        press(x,'esc','k',note=b'Verified primary')
        print('DEGRADED',a.gen,sha(o.a),sha(old),a.nv.hex())
        screen(x,'degraded')
        for tag in ('foreign','occupied'):
            deny=insert(m,x,tag,tag!='foreign',tag=='occupied')
            before=sha(deny.read_bytes())
            press(x,'j',mode=12,note=b'Mirror rejected')
            assert before==sha(deny.read_bytes()) and x.u(k.ONLINE)==1
            assert m.disk.read_bytes()==o.a and x.g.memory(x.p+k.ROOT,32)==a.nv
            print('REJECT',tag,before,a.nv.hex())
            eject(x,tag)
        new=insert(m,x,'newctl')
        press(x,'j',mode=12,note=b'Mirror rebuilt')
        assert trace(x,'rebuilt')=='newctl'
        assert (x.u(k.REBUILT),x.u(k.STEPS),x.u(k.SPARE),x.u(k.LIMIT))==(1,1,1,12)
        o.b[:]=bytes(len(o.b));o.b[:512]=old[:512]
        o.b[(8+STRIDE)*512:(8+STRIDE)*512+SLOT]=a.meta
        o.b[(8+DATA)*512:(8+DATA)*512+3]=b'hix'
        compare(x,new)
        print('RESTORED',x.u(k.REBUILT),x.u(k.STEPS),a.nv.hex())
        screen(x,'rebuilt')
        press(x,'ret','y','ret',mode=12);put(b'hixy');compare(x,new)
        assert (m.path/'replica.img').read_bytes()==old
        eject(x,'newctl')
        press(x,'ret','z','ret',mode=12)
        stale=bytes(o.b)
        put(b'hixyz')
        assert new.read_bytes()==stale and m.disk.read_bytes()==o.a
        print('STALE',a.gen,sha(stale),a.nv.hex())
    assert user_nv(m)==a.nv
    with bay(m,new) as x:
        manual(x)
        assert trace(x,'stale')=='copyctl' and x.u(k.ONLINE)==1
        assert press(x,'ret')[3]==b'hixyz'
        press(x,'esc','j',mode=12,note=b'Mirror rebuilt')
        assert trace(x,'recovered')=='copyctl'
        compare(x,new)
    assert user_nv(m)==a.nv
    offset=(FIRST+DATA)*512+4
    flip(m.disk,offset)
    with bay(m,new) as x:
        manual(x)
        assert trace(x,'cold')=='copyctl'
        assert press(x,'ret',note=b'Replica read')[3]==b'hixyz'
        press(x,'esc','k',mode=12,note=b'Verified')
        compare(x,new)
        print('REPAIRED',offset,lab.counters(x.g,'release')[0],lab.counters(x.g,'replica')[0],a.nv.hex())
    assert user_nv(m)==a.nv
    assert (m.path/'replica.img').read_bytes()==old and m.archive.read_bytes()==m.copy
    print('PASS live eject, degraded commit, wrong serial and occupied disk refusal, blank replacement, stale recovery, cold repair')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
