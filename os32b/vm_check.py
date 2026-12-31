"""Independent post-ready live VM and physical mapping oracle."""
from pathlib import Path
import sys,struct,contextlib,hashlib,time,os
from unittest.mock import patch
from layout import image,packages,k
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os31k'))
import app_check as a
v=a.v
J=0x38b000;C=0x38a000;A=0x373000;R=0x374000;S=0x38c000
ROOTS=0x375000;STEP=0x7000;VA=0x8000000000;P=4096
def q(g,off):return struct.unpack('<Q',g.memory(off,8))[0]
def row(g,p,i):return struct.unpack('<16Q',g.memory(p+J+0x100+i*0x80,128))
def live(g,p,i,package):
    root=p+ROOTS+i*STEP
    m=g.memory(root,STEP)
    expected=bytearray(4*P)
    kv=q(g,p+0x123000)&~0x20
    for off,val in ((0,kv),(8,root+P|7),(P,root+2*P|7),(2*P,root+3*P|7),(3*P,root+6*P|5),(3*P+8,root+4*P|7|1<<63),(3*P+24,root+5*P|7|1<<63)):
        struct.pack_into('<Q',expected,off,val)
    actual=bytearray(m[:4*P])
    for off in range(0,4*P,8):
        ent=struct.unpack_from('<Q',actual,off)[0]
        struct.pack_into('<Q',actual,off,ent&~(0x60 if off>=3*P else 0x20))
    assert actual==expected,('private page tables',i)
    size=struct.unpack_from('<I',package,20)[0]
    assert m[6*P:]==package[32:32+size]+b'\xcc'*(P-size)
    assert q(g,p+R+i*256)==1
    assert q(g,p+R+i*256+8)==root
    heartbeat=struct.unpack_from('<Q',m,4*P+0x40)[0]
    assert q(g,p+R+i*256+0x58)==heartbeat,(i,heartbeat)
    assert struct.unpack_from('<Q',m,6*P-8)[0]==0x12345678
    return heartbeat,m[:4*P],m[4*P:4*P+0x40],m[6*P:]
def stop_after(g,p,bounds,condition,timeout=10):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        g.qmp('cont');time.sleep(.12);v.pause_poll(g,p,bounds)
        if condition():return
    raise AssertionError(('timeout',g.memory(p+J,0x280).hex()))
def run(mode,ram,missing=False,altered=False,soak=False):
    efi,_=image(mode);v.c.EFI=efi;v.c.IMG=k.disk(efi);v.c.READY=v.READY
    pkgs=packages(mode);files=pkgs[:]
    if altered:files[2]=files[2][:-1]+b'\x01'
    disk=a.volume(a.files(files,(0,1) if missing else (0,1,2)))
    absent=missing or altered
    t=time.monotonic()
    with contextlib.closing(v.Guest(ram,False,initial=disk)) as g:
        expected=v.c.expected_map
        def mapping(base,sections,p,d):
            result=expected(base,sections,p,d)
            mask=q(g,p+C+8)
            for i in range(3):
                if mask>>i&1:
                    off=p+ROOTS+i*STEP+6*P;result[off]=(off,False,False)
            return result
        with patch.object(v.c,'expected_map',mapping):
            p,base,sections,bounds,*_=v.ready(g)
        assert q(g,p+128)==2 and q(g,p+A+8)==0
        assert q(g,p+C+8)==(3 if absent else 7)
        serial=a.read_serial(g);assert (b'Apps 0/2' if absent else b'Apps 0/3') in serial
        a.check_screen(g,p,3 if absent else 7,0)
        stop_after(g,p,bounds,lambda:all(q(g,p+ROOTS+i*STEP+4*P+0x40)>2 for i in (0,1)))
        before=[live(g,p,i,pkgs[i]) for i in (0,1)]
        assert [row(g,p,i)[:6] for i in (0,1)]==[(1,0,1,1,0,0),(1,0,0,1,0,0)]
        assert q(g,p+S+0x100+56)==10 and q(g,p+S+0x140+56)==8589934593
        if not absent:
            assert row(g,p,2)[0]==1 and row(g,p,2)[6]==0 # post-ready pre-fault snapshot
            target=3 if mode=='exhaust' else 1 if mode=='finish' else 2
            stop_after(g,p,bounds,lambda:(row(g,p,2)[0]==target and (row(g,p,2)[1]==1 if mode in ('exhaust','finish') else q(g,p+ROOTS+2*STEP+4*P+0x40)>2)),timeout=15)
            r=row(g,p,2)
            if mode=='exhaust':
                assert r[:8]==(3,1,3,2,2,3,3,6),r
                assert q(g,p+C+8)==3 and g.memory(p+ROOTS+2*STEP,STEP)==bytes(STEP)
            elif mode=='finish':
                assert r[:8]==(1,1,1,0,0,1,0,0) and r[11]==3,r
                assert q(g,p+C+8)==3 and g.memory(p+ROOTS+2*STEP,STEP)==bytes(STEP)
            else:
                assert r[:8]==(2,0,2,1,1,1,1,0x100 if mode=='spin' else 6),r
                assert q(g,p+C+8)==7;live(g,p,2,pkgs[2])
            events=v.events(g,p+ROOTS+2*STEP)
            if mode=='spin':assert sum(x[0]==0x20 and x[3]==3 for x in events)>=32,events[-10:]
            else:assert sum(x[:4]==(6,0,0,3) for x in events)==(3 if mode=='exhaust' else 0 if mode=='finish' else 1)
            print('  recovery journal',r[:13],flush=True)
        else:
            assert row(g,p,2)[1]==1 and g.memory(p+ROOTS+2*STEP,STEP)==bytes(STEP)
            assert q(g,p+C+64+2*32)==(2 if missing else 3)
        after=[live(g,p,i,pkgs[i]) for i in (0,1)]
        for b,c in zip(before,after):
            # A/D bits may change; completed initialization bytes and code stay.
            assert (c[0]>=b[0] if absent else c[0]>b[0]) and c[2:]==b[2:]
        g.qmp('cont')
        for idx,value in enumerate((42,43,44),1):
            os.write(g.tx,bytes([value]))
            ack=struct.unpack('<8s3Q',v.c.readn(g.rx,32));assert ack[:3]==(b'PZACK002',value,idx),ack
        time.sleep(.3);v.pause_poll(g,p,bounds)
        final=[live(g,p,i,pkgs[i]) for i in (0,1)]
        for b,f in zip(after,final):assert f[0]>b[0] and f[2:]==b[2:]
        if soak:
            assert mode=='normal' and not absent
            fixed=[row(g,p,i) for i in range(3)]
            t0=time.monotonic()
            stop_after(g,p,bounds,lambda:all(q(g,p+ROOTS+i*STEP+4*P+0x40)>250 for i in range(3)),timeout=30)
            soaked=[live(g,p,i,pkgs[i]) for i in range(3)]
            assert all(row(g,p,i)==fixed[i] for i in range(3))
            assert all(q(g,p+R+i*256+0x20)>250 for i in range(3))
            assert q(g,p+A+0x38)==1 and q(g,p+A+0x98)==0
            print('PASS sustained lifetime beyond historical 128-call cap', [x[0] for x in soaked],f'additional {time.monotonic()-t0:.3f}s',flush=True)
        assert g.disk.read_bytes()==disk and q(g,p+A+8)==0
        print(f'PASS {mode} {ram} MiB missing={missing} altered={altered}: survivor heartbeats {[(b[0],c[0],f[0]) for b,c,f in zip(before,after,final)]}; UART, SDK, exact mappings, unchanged disk; {time.monotonic()-t:.3f}s',flush=True)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--case',choices=('normal','spin','exhaust','finish','missing','altered','all'),default='all');p.add_argument('--soak',action='store_true');args=p.parse_args()
    for mode,ram,missing,altered in [('normal',256,False,False),('normal',384,False,False),('spin',256,False,False),('exhaust',256,False,False),('finish',256,False,False),('normal',256,True,False),('normal',256,False,True)]:
        if args.case=='all' or args.case==('missing' if missing else 'altered' if altered else mode):run(mode,ram,missing,altered,args.soak and mode=='normal' and not missing and not altered)
