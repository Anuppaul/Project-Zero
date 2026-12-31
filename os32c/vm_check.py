"""Live QMP/TCG independent oracle for isolated policy and capability lifecycle."""
from pathlib import Path
import sys,struct,contextlib,time,os
from unittest.mock import patch
from layout import image,packages,k
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os31k'))
import app_check as a
v=a.v
J=0x38b000;C=0x38a000;R=0x374000;A=0x373000;ROOTS=0x375000;STEP=0x7000;P=4096;E=J+0x300;CAP=J+0x400
def q(g,off):return struct.unpack('<Q',g.memory(off,8))[0]
def row(g,p,i):return struct.unpack('<16Q',g.memory(p+J+0x100+i*0x80,128))
def table(g,p,i):return struct.unpack('<8Q',g.memory(p+CAP+i*64,64))
def event(g,p):return struct.unpack('<11Q',g.memory(p+E,88))
def live(g,p,i,pkg):
    root=p+ROOTS+i*STEP;m=g.memory(root,STEP);expected=bytearray(4*P)
    for off,val in ((0,q(g,p+0x123000)&~0x20),(8,root+P|7),(P,root+2*P|7),(2*P,root+3*P|7),(3*P,root+6*P|5),(3*P+8,root+4*P|7|1<<63),(3*P+24,root+5*P|7|1<<63)):struct.pack_into('<Q',expected,off,val)
    actual=bytearray(m[:4*P])
    for off in range(0,4*P,8):
        x=struct.unpack_from('<Q',actual,off)[0];struct.pack_into('<Q',actual,off,x&~(0x60 if off>=3*P else 0x20))
    assert actual==expected,('private paging',i)
    size=struct.unpack_from('<I',pkg,20)[0]
    assert m[6*P:]==pkg[32:32+size]+b'\xcc'*(P-size)
    assert q(g,p+R+i*256)==1 and q(g,p+R+i*256+8)==root
    heartbeat=struct.unpack_from('<Q',m,4*P+0x40)[0]
    if i!=1:assert q(g,p+R+i*256+0x58)==heartbeat
    assert struct.unpack_from('<Q',m,6*P-8)[0]==0x12345678
    return heartbeat,m[4*P:4*P+0x40],m[6*P:]
def wait(g,p,bounds,predicate,timeout=15):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        g.qmp('cont');time.sleep(.10);v.pause_poll(g,p,bounds)
        if predicate():return
    raise AssertionError(('timeout',event(g,p),row(g,p,2),[table(g,p,i) for i in range(4)]))
def run(mode,ram=256,missing=False):
    efi,_=image(mode);v.c.EFI=efi;v.c.IMG=k.disk(efi);v.c.READY=v.READY
    pkgs=packages(mode);disk=a.volume(a.files(pkgs,(0,2) if missing else (0,1,2)));t=time.monotonic()
    with contextlib.closing(v.Guest(ram,False,initial=disk)) as g:
        original=v.c.expected_map
        def mapping(base,sections,p,d):
            result=original(base,sections,p,d);mask=q(g,p+C+8)
            for i in range(3):
                if mask>>i&1:
                    x=p+ROOTS+i*STEP+6*P;result[x]=(x,False,False)
            return result
        with patch.object(v.c,'expected_map',mapping):p,base,sections,bounds,*_=v.ready(g)
        a.read_serial(g);a.check_screen(g,p,5 if missing else 7,0)
        wait(g,p,bounds,lambda:q(g,p+ROOTS+4*P+0x40)>2)
        before=live(g,p,0,pkgs[0]);assert table(g,p,0)[:6]==(0,0,1,5,1,1)
        assert row(g,p,0)[3]==1 # forbidden policy object request
        assert q(g,p+0x38c100+56)==10
        if mode=='revoke':
            wait(g,p,bounds,lambda:q(g,p+ROOTS+2*STEP+4*P+0x40)>3)
            assert table(g,p,2)[:6]==(2,2,1,5,0,2) and row(g,p,2)[3]==4
            assert event(g,p)[9:]==(0,0)
            live(g,p,2,pkgs[2])
        elif mode in ('normal','spin') and not missing:
            wait(g,p,bounds,lambda:row(g,p,2)[0]==2 and q(g,p+ROOTS+2*STEP+4*P+0x40)>3)
            assert table(g,p,2)[:6]==(2,2,2,5,1,2)
            assert row(g,p,2)[:8]==(2,0,2,1,1,1,1,0x100 if mode=='spin' else 6)
            e=event(g,p);assert e[0]==0 and e[4]==1 and e[6:]==(2,1,1,1,0),e
            live(g,p,2,pkgs[2])
        else:
            expected=3 if mode in ('exhaust','overrequest') else 1
            denials=7 if mode=='overrequest' else 6 if mode=='exhaust' else 2 if mode=='deny' else 0
            wait(g,p,bounds,lambda:row(g,p,2)[0]==expected and row(g,p,2)[1]==1 and event(g,p)[0]==0 and event(g,p)[9]>0 and event(g,p)[6]>=denials)
            r=row(g,p,2);e=event(g,p)
            assert q(g,p+C+8)==(1 if missing or mode=='policyfault' else 3)
            assert g.memory(p+ROOTS+2*STEP,STEP)==bytes(STEP)
            assert table(g,p,2)[4]==0
            if missing or mode in ('policyfault','stall'):assert e[4]==0 and e[7]==0 and e[9:]==(1,1),e
            elif mode=='deny':assert r[0]==1 and r[4:7]==(0,1,1) and e[4]==1 and e[6:]==(2,1,0,1,0),e
            else:assert r[4:7]==(2,3,3) and e[4]==3 and e[6:]==(7 if mode=='overrequest' else 6,3,0,3,0),e
        after=live(g,p,0,pkgs[0]);assert after[0]>=before[0] and before[1:]==after[1:]
        if not missing and mode!='policyfault':
            policy=live(g,p,1,pkgs[1]);assert table(g,p,3)[:5]==(1,3,1,10,1)
            if mode!='revoke':assert q(g,p+ROOTS+STEP+4*P+0x48)==(0x100 if mode=='spin' else 6)
        else:
            assert g.memory(p+ROOTS+STEP,STEP)==bytes(STEP) and table(g,p,3)[4]==0
        trace=a.sc.trace(g,p)
        calls=[(i,r['RAX'],r['RBX'],r['RCX'],r['RDX'],r['RSI']) for i,vec,err,sw,r in trace if vec==128]
        assert any(x[0]==0 and x[1]==0x24 and x[3:5]==(3,1) for x in calls)
        if not missing and mode not in ('policyfault','revoke','stall'):
            assert any(x[0]==1 and x[1]==0x25 and x[3:5]==(3,1) for x in calls)
        if missing or mode in ('policyfault','stall'):assert not any(x[0]==1 and x[1]==0x25 for x in calls)
        if mode=='revoke':
            assert sum(x[0]==2 and x[1]==0x26 for x in calls)==2
            assert any(x[0]==2 and x[1]==0x24 and x[3:5]==(2,1) for x in calls)
            assert any(x[0]==2 and x[1]==0x23 and x[3:5]==(4,1) for x in calls)
        g.qmp('cont')
        for i,x in enumerate((42,43),1):
            os.write(g.tx,bytes([x]));assert struct.unpack('<8s3Q',v.c.readn(g.rx,32))[:3]==(b'PZACK002',x,i)
        time.sleep(.3);v.pause_poll(g,p,bounds)
        final=live(g,p,0,pkgs[0]);assert final[0]>after[0] and final[1:]==after[1:]
        if not missing and mode!='policyfault':assert live(g,p,1,pkgs[1])[0]>policy[0]
        assert g.disk.read_bytes()==disk and q(g,p+A+8)==0
        print('  event',event(g,p),'service',row(g,p,2)[:13],flush=True)
        print(f'PASS {mode} {ram} MiB missing-policy={missing}: capability/actual CPL3 policy, survivor {before[0]} -> {after[0]} -> {final[0]}, exact mappings and unchanged disk; {time.monotonic()-t:.3f}s',flush=True)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--case',default='all');args=p.parse_args()
    for mode,ram,missing in [('normal',256,False),('normal',384,False),('deny',256,False),('exhaust',256,False),('overrequest',256,False),('spin',256,False),('normal',256,True),('policyfault',256,False),('stall',256,False),('revoke',256,False)]:
        if args.case=='all' or args.case==('missing' if missing else mode):run(mode,ram,missing)
