"""Mount admission, independent faults, fallback, live healing and rollback."""
from lab43p import *
from repair43i import flip
def writes(x):
    return tuple(lab.counters(x.g,d)[0] for d in ('release','replica'))
def repair(m):
    o=Model(m)
    o.execute('format')
    o.execute('put',b'one',b'hello'*1500)
    o.execute('put',b'two',b'second')
    a,r=m.disk,m.path/'replica.img'
    def deny(tag,**kw):
        before=sha(a.read_bytes()),sha(r.read_bytes())
        with live(m,**kw) as x:
            press(x,'f9','v',mode=2,note=b'Volume unavailable')
            assert not x.u(j.MOUNT)
        assert before==(sha(a.read_bytes()),sha(r.read_bytes())) and user_nv(m)==o.nv
        print('DENIED',tag,o.nv.hex(),flush=True)
    deny('absent',mirror=False)
    deny('identity',other=m.eui^7)
    flip(r,15);deny('role');flip(r,15)
    # OVMF repairs an invalid secondary GPT before the OS starts. Both
    # headers must be valid to test a changed but consistent partition map.
    changed=bytearray(o.a)
    for header,table in [(1,2),(m.sectors-1,m.sectors-33)]:
        h,t=header*512,table*512
        changed[t+256+56]=ord('X')
        struct.pack_into('<I',changed,h+88,zlib.crc32(changed[t:t+16384]))
        changed[h+16:h+20]=bytes(4)
        struct.pack_into('<I',changed,h+16,zlib.crc32(changed[h:h+92]))
    a.write_bytes(changed);deny('layout');a.write_bytes(o.a)
    base1,base2=FIRST*512,8*512
    da,dr=base1+DATA*512,base2+DATA*512
    # Damage a byte outside the displayed window and a different file on NS2.
    flip(a,base1+1356);flip(a,da+7100);flip(r,dr+8192+4000)
    with live(m) as x:
        assert mount(x)[5]==2
        assert press(x,'ret',mode=14,note=b'Replica read')[3]==(b'hello'*13)[:64]
        assert writes(x)==(0,0)
        press(x,'esc','k',mode=12,note=b'Verified')
        visible(x,o)
        assert writes(x)==(SLOT+8192,4096),writes(x)
        print('REPAIRED',*writes(x))
        press(x,'k',mode=12,note=b'Verified')
        assert writes(x)==(SLOT+8192,4096)
    o.check()
    flip(r,base2+130000)
    with live(m) as x:
        assert mount(x)[5]==1
        press(x,'k',mode=12,note=b'Verified')
        assert writes(x)==(0,SLOT)
        print('REPAIRED',*writes(x))
    o.check()
    flip(a,da);flip(r,dr+23)
    with live(m) as x:
        mount(x)
        press(x,'ret',mode=2,note=b'Storage error')
        assert not x.u(j.MOUNT)
        press(x,'v','k',mode=2,note=b'Storage error')
        assert not x.u(j.MOUNT) and writes(x)==(0,0)
    flip(a,da);flip(r,dr+23)
    o.check()
    before=a.read_bytes(),r.read_bytes()
    with live(m) as x:
        mount(x)
        press(x,'down','r',*'backup',mode=16)
        commit(x,o,'rename',b'two',other=b'backup')
    o.check()
    o.execute('get',b'backup')
    a.write_bytes(before[0]);r.write_bytes(before[1])
    deny('replay')
    print('PASS mount admission, both repair directions, double damage, maintenance exchange and replay refusal')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),163847) as m:repair(m)
