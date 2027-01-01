"""Exercise primary hot removal, a degraded remount and return of the original medium."""
from primary43u import *

def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    def check(x,name):
        drives=members(x)
        ident=drives[0]['qdev_id'] if drives else 'empty'
        print('PRIMARY',name,ident,x.u(k.ONLINE),x.u(k.MASK),x.u(k.LIMIT),
              x.u(k.SWITCHES),x.u(k.RESTORED),x.g.proc.pid,a.nv.hex(),flush=True)
        assert x.g.memory(x.p+k.M,SLOT)==a.meta and x.g.memory(x.p+k.ROOT,32)==a.nv
        assert (m.path/'replica.img').read_bytes()==o.b
    with primary(m,20,32) as x:
        manual(x)
        press(x,'n','a','ret',mode=12)
        a.put(0,b'a',0,bytes(4096));a.disks(x)
        press(x,'ret','h','i','ret',mode=12)
        a.put(0,b'a',2,b'hi'.ljust(4096,b'\0'));a.disks(x)
        check(x,'mounted')
        old=bytes(o.a)
        # No input or guest state manipulation during promotion.
        x.g.qmp('device_del',id='replacement')
        x.wait(lambda:not members(x) and x.u(k.ONLINE)==2 and ui(x)[1][5]==2,'automatic promotion')
        assert x.u(k.LIMIT)==32 and x.u(k.FAILURE)==1 and x.u(k.SWITCHES)==1
        assert ui(x)[2].startswith(b'Primary offline')
        settle(x);check(x,'automatic');screen(x,'promoted')
        press(x,'u',mode=2)
        assert manual(x)[5]==2
        check(x,'remount')
        press(x,'t',mode=12,note=b'Automatic')
        press(x,'ret','x','ret',mode=12)
        a.put(0,b'a',3,b'hix'.ljust(4096,b'\0'))
        assert old==m.disk.read_bytes()
        check(x,'edited')
        print('DISKS',a.gen,sha(old),sha(o.b),a.nv.hex())
        press(x,'s',*'131072','ret',mode=12)
        a.cap=64
        raw=b'hix'.ljust(131072,b'\0')
        a.put(0,b'a',len(raw),raw)
        assert old==m.disk.read_bytes() and ui(x)[1][3]==64
        press(x,'k',note=b'Verified mirror')
        check(x,'scaled')
        print('DISKS',a.gen,sha(old),sha(o.b),a.nv.hex())
        blank=m.path/'empty.img'
        with blank.open('xb') as f:f.truncate(m.sectors*512)
        insert(m,x,blank,'wrong')
        press(x,'j',mode=12,note=b'Mirror rejected')
        assert not any(blank.read_bytes()) and m.disk.read_bytes()==old
        check(x,'rejected')
        x.g.qmp('device_del',id='wrong')
        press(x,'d',mode=12,note=b'Degraded / mirror')
        x.wait(lambda:not members(x),'discard unsuitable controller')
        insert(m,x,m.disk)
        press(x,'j',mode=12,note=b'Mirror rebuilt')
        assert (x.u(k.STEPS),x.u(k.REBUILT),x.u(k.LIMIT))==(1,32,24)
        # Rebuild only the current slot and live pages. Unpublished data
        # and the secondary's obsolete slot are deliberately excluded.
        o.a[:]=old
        start=(FIRST+528+8)*512
        o.a[start:start+len(raw)]=raw
        o.a[FIRST*512:FIRST*512+SLOT]=a.meta
        assert m.disk.read_bytes()==o.a
        check(x,'restored');screen(x,'restored')
        press(x,'k',mode=12,note=b'Verified / copies')
        assert x.u(k.SWITCHES)==1 and x.u(k.ONLINE)==3
        press(x,'s','3','ret',mode=12)
        a.cap=16;a.put(0,b'a',3,b'hix'.ljust(4096,b'\0'),area=0)
        a.disks(x);check(x,'shrunk')
        assert ui(x)[1][3]==16
    o.check()
    with primary(m,24,32) as x:
        assert manual(x)[5]==3
        assert press(x,'ret')[3]==b'hix'
        press(x,'esc','k',mode=12,note=b'Verified / copies')
        a.disks(x);check(x,'cold')
    o.check()
    print('PASS primary removal, automatic promotion, remount, capacity growth, refusal, live return, shrink and cold reads')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
