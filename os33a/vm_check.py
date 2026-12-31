"""Independent QMP/TCG runtime application admission/lifecycle oracle."""
from pathlib import Path
import sys,struct,contextlib,time,os
from unittest.mock import patch
from layout import image,packages,k
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os31k'))
import app_check as a
v=a.v
J=0x38b000;C=0x38a000;R=0x374000;A=0x373000;ROOTS=0x375000;STEP=0x7000;P=4096;E=J+0x300;CAP=J+0x400;D=J+0x600
def q(g,off):return struct.unpack('<Q',g.memory(off,8))[0]
def row(g,p,i):return struct.unpack('<16Q',g.memory(p+J+0x100+i*0x80,128))
def cap(g,p,i):return struct.unpack('<8Q',g.memory(p+CAP+i*64,64))
def life(g,p):return struct.unpack('<10Q',g.memory(p+D,80))
def live(g,p,i,pkg):
    root=p+ROOTS+i*STEP;m=g.memory(root,STEP);expected=bytearray(4*P)
    for off,val in ((0,q(g,p+0x123000)&~0x20),(8,root+P|7),(P,root+2*P|7),(2*P,root+3*P|7),(3*P,root+6*P|5),(3*P+8,root+4*P|7|1<<63),(3*P+24,root+5*P|7|1<<63)):struct.pack_into('<Q',expected,off,val)
    actual=bytearray(m[:4*P])
    for off in range(0,4*P,8):
        x=struct.unpack_from('<Q',actual,off)[0];struct.pack_into('<Q',actual,off,x&~(0x60 if off>=3*P else 0x20))
    assert actual==expected,('private paging',i)
    size=struct.unpack_from('<I',pkg,20)[0];assert m[6*P:]==pkg[32:32+size]+b'\xcc'*(P-size)
    assert q(g,p+R+i*256)==1 and q(g,p+R+i*256+8)==root
    heartbeat=struct.unpack_from('<Q',m,4*P+0x40)[0]
    if i!=1:assert q(g,p+R+i*256+0x58)==heartbeat
    assert struct.unpack_from('<Q',m,6*P-8)[0]==0x12345678
    return heartbeat,m[4*P:4*P+0x40],m[6*P:]
def wait(g,p,bounds,pred,timeout=15):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        g.qmp('cont');time.sleep(.12);v.pause_poll(g,p,bounds)
        if pred():return
    raise AssertionError(('timeout',life(g,p),row(g,p,2),cap(g,p,2)))
def empty(g,p):
    assert q(g,p+C+8)==3 and q(g,p+R+512)==0 and cap(g,p,2)[4]==0
    assert g.memory(p+ROOTS+2*STEP,STEP)==bytes(STEP)
def run(mode,ram=256,missing=False,altered=False):
    efi,_=image(mode);v.c.EFI=efi;v.c.IMG=k.disk(efi);v.c.READY=v.READY
    pkgs=packages(mode);files=pkgs[:]
    if altered:files[2]=files[2][:-1]+b'\x01'
    disk=a.volume(a.files(files,(0,1) if missing else (0,1,2)));t=time.monotonic()
    with contextlib.closing(v.Guest(ram,False,initial=disk)) as g:
        original=v.c.expected_map
        def mapping(base,sections,p,d):
            result=original(base,sections,p,d);mask=q(g,p+C+8)
            for i in range(3):
                if mask>>i&1:
                    x=p+ROOTS+i*STEP+6*P;result[x]=(x,False,False)
            return result
        with patch.object(v.c,'expected_map',mapping):p,base,sections,bounds,*_=v.ready(g)
        serial=a.read_serial(g);assert b'Apps 0/2' in serial,serial[-100:]
        a.check_screen(g,p,3,0)
        wait(g,p,bounds,lambda:q(g,p+ROOTS+4*P+0x40)>2)
        first=live(g,p,0,pkgs[0]);assert row(g,p,0)[3]==1 and q(g,p+0x38c100+56)==10
        assert cap(g,p,3)[:5]==(1,3,1,122,1)
        if mode in ('cycle','fault'):
            wait(g,p,bounds,lambda:row(g,p,2)[0]==2 and q(g,p+ROOTS+2*STEP+4*P+0x40)>3)
            state=life(g,p);r=row(g,p,2)
            assert cap(g,p,2)[:6]==(2,2,2,5,1,2) and q(g,p+C+8)==7
            if mode=='cycle':
                assert state[:6]==(0,2,1,2,2,0) and state[7]==1 and state[8]>0 and state[9]==2,state
                assert r[:8]==(2,0,2,1,0,1,0,0),r
            else:
                assert state[:6]==(0,1,0,1,1,0),state
                assert r[:8]==(2,0,2,1,1,1,1,6),r
            live(g,p,2,pkgs[2])
        elif mode in ('close','exit'):
            wait(g,p,bounds,lambda:row(g,p,2)[5]==1 and life(g,p)[0]==0)
            state=life(g,p);empty(g,p)
            if mode=='close':
                assert state[:6]==(0,1,1,3,1,0) and state[7]==1 and state[8]>0,state
            else:assert state[:6]==(0,1,0,1,1,0) and row(g,p,2)[11]==3,state
        elif mode=='reject':
            wait(g,p,bounds,lambda:q(g,p+ROOTS+STEP+4*P+0x48)==3)
            state=life(g,p);empty(g,p)
            assert state[:7]==(0,2,0,1,0,2,2 if missing else 3),state
            assert row(g,p,2)[0]==0 and cap(g,p,2)==(0,)*8
        else:
            wait(g,p,bounds,lambda:q(g,p+ROOTS+STEP+4*P+0x40)>3)
            empty(g,p);state=life(g,p);assert state[:6]==(0,0,0,1,0,0),state
            assert row(g,p,2)[0]==0 and cap(g,p,2)==(0,)*8
        after=live(g,p,0,pkgs[0]);assert after[0]>=first[0] and after[1:]==first[1:]
        # Independent CPU trace: only the admitted manager can request launch.
        tr=a.sc.trace(g,p)
        calls=[(i,r['RAX'],r['RBX'],r['RCX'],r['RDX']) for i,vec,err,sw,r in tr if vec==128]
        assert any(i==0 and op==0x27 and obj==3 for i,op,gen,obj,epoch in calls)
        if mode!='no_launch':
            assert any(i==1 and op==0x27 and gen==0 and obj==3 and epoch==1 for i,op,gen,obj,epoch in calls)
        if mode in ('reject','no_launch'):assert not any(i==2 for i,*_ in tr)
        if mode=='fault':
            assert sum(i==2 and vec==6 for i,vec,err,sw,r in tr)==1
            assert any(i==1 and op==0x25 for i,op,gen,obj,epoch in calls)
        if mode=='exit':assert sum(i==2 and op==2 for i,op,gen,obj,epoch in calls)==1
        if mode in ('cycle','close'):assert not any(i==2 and op==2 for i,op,gen,obj,epoch in calls)
        if mode in ('cycle','fault'):
            assert [epoch for i,op,gen,obj,epoch in calls if i==2 and op==0x23]==[1,1,2]
        if mode=='cycle':
            assert [(op,gen) for i,op,gen,obj,epoch in calls if i==1 and op in (0x27,0x28)]==[(0x27,0),(0x28,1),(0x27,1),(0x28,1)]
        if mode=='close':
            assert [(op,gen) for i,op,gen,obj,epoch in calls if i==1 and op in (0x27,0x28)]==[(0x27,0),(0x27,1),(0x28,0),(0x28,1)]
        g.qmp('cont')
        for i,x in enumerate((42,43),1):
            os.write(g.tx,bytes([x]));assert struct.unpack('<8s3Q',v.c.readn(g.rx,32))[:3]==(b'PZACK002',x,i)
        time.sleep(.3);v.pause_poll(g,p,bounds)
        final=live(g,p,0,pkgs[0]);assert final[0]>after[0] and final[1:]==after[1:]
        assert g.disk.read_bytes()==disk and q(g,p+A+8)==0
        print('  lifecycle',life(g,p),'service',row(g,p,2)[:13],flush=True)
        print(f'PASS {mode} {ram} MiB missing={missing} altered={altered}: runtime lifecycle, actual CPL3 caller, survivor {first[0]} -> {after[0]} -> {final[0]}, exact mappings, unchanged disk; {time.monotonic()-t:.3f}s',flush=True)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--case',default='all');args=p.parse_args()
    for mode,ram,missing,altered in [('cycle',256,False,False),('cycle',384,False,False),('close',256,False,False),('fault',256,False,False),('exit',256,False,False),('no_launch',256,False,False),('reject',256,True,False),('reject',256,False,True)]:
        if args.case=='all' or args.case==('missing' if missing else 'altered' if altered else mode):run(mode,ram,missing,altered)
