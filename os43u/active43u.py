"""Retire the primary during a background resize with an unsaved editor."""
from primary43u import *

def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    size=8<<20
    with primary(m,20,32) as x:
        mount(x)
        for i,name in enumerate('ab'):
            press(x,'n',name,'ret',mode=12)
            a.put(i,name.encode(),0,bytes(4096));a.disks(x)
        old=bytearray(o.a)
        press(x,'t','up','h',*str(size),'ret',mode=12,note=b'Background started')
        assert press(x,'down','ret','z',mode=14)[3]==b'z'
        def progress():
            return x.u(k.PROGRESS+k.STRAND)
        x.wait(lambda:progress()>0,'first transfer')
        before=progress()
        assert x.u(k.STATUS+k.STRAND)==2
        x.g.qmp('device_del',id='replacement')
        x.wait(lambda:not members(x) and x.u(k.ONLINE)==2,'live retirement')
        x.wait(lambda:progress()>before,'continued transfer')
        after=progress()
        assert x.u(k.STATUS+k.STRAND)==2 and x.u(k.LIMIT)==32
        assert ui(x)[0]==14 and ui(x)[3]==b'z'
        print('ACTIVE_SWITCH',before,after,x.u(k.SWITCHES),x.u(k.LIMIT),ui(x)[3],a.nv.hex(),flush=True)
        x.wait(lambda:not x.u(U+0xbf0) and ui(x)[2].startswith(b'Background operation saved'),'resized',180)
        a.cap=a.maximum
        a.put(0,b'a',size,bytes(size),area=2)
        assert ui(x)[0]==14 and ui(x)[3]==b'z'
        for gen in (4,5):
            if gen==5:
                press(x,'ret',mode=12,note=b'File saved')
                a.put(1,b'b',1,b'z'.ljust(4096,b'\0'),area=0)
            assert x.g.memory(x.p+k.M,SLOT)==a.meta and x.g.memory(x.p+k.ROOT,32)==a.nv
            assert m.disk.read_bytes()==old and (m.path/'replica.img').read_bytes()==o.b
            print('DISKS',gen,sha(old),sha(o.b),a.nv.hex(),flush=True)
        insert(m,x,m.disk)
        assert joined(x)==[1,1,0,3,3,24,2,2049]
        press(x,mode=12,note=b'Mirror rebuilt')
        assert x.u(k.STEPS)==2 and x.u(k.REBUILT)==2049 and x.u(k.LIMIT)==24
        old[FIRST*512:FIRST*512+SLOT]=a.meta
        old[(FIRST+528)*512]=ord('z')
        assert m.disk.read_bytes()==old and (m.path/'replica.img').read_bytes()==o.b
        print('ACTIVE_RETURN',x.u(k.REBUILT),x.u(k.LIMIT),sha(old),a.nv.hex())
    assert user_nv(m)==a.nv
    with primary(m,24,32) as x:
        assert mount(x)[5]==3
        assert press(x,'ret','f7')[3]==b'00'*64 and sizes(x)==(size,size-64)
        assert press(x,'esc','down','ret')[3]==b'z'
        press(x,'esc','k',mode=12,note=b'Verified / copies')
        assert m.disk.read_bytes()==old and (m.path/'replica.img').read_bytes()==o.b
        print('ACTIVE_COLD',sha(old),a.nv.hex())
    print('PASS active resize, retained draft across primary loss, continued I/O, verified return and cold reads')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
