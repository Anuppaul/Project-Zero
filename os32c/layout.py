"""R32-C literal-byte isolated recovery policy and bounded capability table."""
from pathlib import Path
import sys,struct,importlib.util
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os32b'))
spec=importlib.util.spec_from_file_location('r32b_layout',ROOT/'os32b/layout.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
k=b.k
J,C,A,R,S,ROOTS,STEP,VA,U,TICK=b.J,b.C,b.A,b.R,b.S,b.ROOTS,b.STEP,b.VA,b.U,b.TICK
d,q,record,private=b.d,b.q,b.record,b.private
E=J+0x300
CAP=J+0x400
def cap(i):return CAP+i*64
def program(i,mode='normal'):
    if i==0:
        # Same persistent SDK worker; its unauthorized request now targets
        # policy object 3 rather than another task's self object.
        raw,labels=b.program(0)
        old=bytes.fromhex('6a23586a015a6a0259cd80')
        assert raw.count(old)==1
        return raw.replace(old,bytes.fromhex('6a24586a015a6a0359cd80')),labels
    if i==2 and mode!='revoke':
        return b.program(2,'exhaust' if mode in ('exhaust','overrequest') else 'spin' if mode=='spin' else 'normal')
    raw=bytearray();labels={};refs=[]
    def h(s):raw.extend(bytes.fromhex(s))
    def L(n):labels[n]=len(raw)
    def br(op,n):h(op);refs.append((len(raw),n,1));h('00')
    def near(n):h('e9');refs.append((len(raw),n,4));h('00000000')
    def ck(v):
        h('4883f8'+f'{v&255:02x}');br('75','bad')
    def req(op,gen,obj):h(f'6a{op:02x}58 6a{gen:02x}5a 6a{obj:02x}59 cd80')
    h('48bf'+q(U)+'6878563412')
    if i==1:
        # Real isolated policy, with no access to kernel journal or tables.
        # It retrieves an event over authenticated IPC and decides separately.
        if mode=='policyfault':h('0f0b')
        L('poll');h('48ff4740')
        req(0x24,1,3)
        h('4885c0');br('74','poll');br('78','bad')
        h('48895748') # record the authenticated fault reason returned in RDX
        if mode=='stall':br('eb','poll')
        h('4889c3 48ffc3 31f6') # deliberately wrong token, quarantine action
        req(0x25,1,3);ck(-13)
        h('48ffcb 31f6')
        if mode!='deny':
            h('48837f4806');br('74','reason_ok')
            h('48817f4800010000');br('75','decide')
            L('reason_ok')
            if mode!='overrequest':
                h('4883fb02');br('77','decide')
            h('be01000000')
        L('decide');req(0x25,1,3)
        if mode=='overrequest':
            h('4883f8f3');br('75','accepted')
            h('31f6');req(0x25,1,3)
            L('accepted')
        ck(0)
        # Exact duplicate is rejected after event consumption.
        req(0x25,1,3);ck(-13)
        if mode=='overrequest':near('poll')
        else:br('eb','poll')
    else:
        req(0x23,1,2);ck(0)
        req(0x24,1,2);ck(-13) # valid subject/epoch, wrong right
        req(0x23,1,4);ck(-13) # out-of-range object
        req(0x26,1,2);ck(0)
        req(0x23,1,2);ck(-13)
        req(0x26,1,2);ck(-13)
        h('31db')
        L('loop');h('48ffc3 48ff4740 483b5f40');br('75','bad')
        h('48813c2478563412');br('75','bad')
        h('6a0158cd80');ck(0);br('eb','loop')
    L('bad');h('0f0b')
    for at,n,size in refs:
        delta=labels[n]-at-size
        if size==1:assert -128<=delta<=127,(i,n,delta);raw[at]=delta&255
        else:struct.pack_into('<i',raw,at,delta)
    assert len(raw)<=160,(i,len(raw))
    return bytes(raw),labels
def packages(mode='normal'):
    out=[]
    for i in range(3):
        raw,_=program(i,mode)
        out.append(struct.pack('<8s6I',b'PZAPP001',1,i,k.apps.RIGHTS[i],len(raw),0,0)+raw+bytes(160-len(raw)))
    return out
class Scheduler:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def h(self,s):
        if s=='4983be'+d(0x50)+'23':s='4983be'+d(0x50)+'26'
        self.a.h(s)
class Dispatch:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def l(self,n):
        self.a.l(n)
        if n=='app_service_core':
            self.a.h('49837e5023');self.a.r('0f83','c_capability')
class Session:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def r(self,op,n):
        if op=='e8' and n=='app_task_run':
            for i in range(4):
                subject=i if i<3 else 1
                self.a.h('41f787'+d(C+8)+d(1<<subject));self.a.r('0f84','c_init_skip_'+str(i))
                for off,val in ((0,subject),(8,i),(16,1),(24,5 if i<3 else 10),(32,1)):
                    self.a.h('49c787'+d(cap(i)+off)+d(val))
                self.a.l('c_init_skip_'+str(i))
        self.a.r(op,n)
def supervisor(a):
    h,L,j=a.h,a.l,a.r
    def cmp(off,n,cc='85',target='panic'):
        h('4983bf'+d(off)+f'{n&255:02x}');j('0f'+cc,target)
    def setv(off,n):h('49c787'+d(off)+d(n))
    def load(off):h('498b87'+d(off))
    def save(off):h('498987'+d(off))
    def inc(off):h('498387'+d(off)+'01');j('0f82','panic')
    def clear(off,n):h('498dbf'+d(off)+'31c0 b9'+d(n)+'fc f348ab')
    def call(n):j('e8',n);h('4885c0');j('0f85','panic')
    def mask_sync():
        load(C+8);save(A+0x88);load(C+16);save(A+0x90)
    def caller_row():h('4c89e7 48c1e707 498dbc3f'+d(J+0x100))
    L('c_capability')
    h('48b8'+b'PZPSVC01'.hex()+'493987'+d(J));j('0f85','panic')
    # Fixed object table: full-width object and generation, exact caller,
    # rights and active bit checked before entering any operation.
    h('498b4660 4883f803');j('0f87','c_denied')
    h('4889c7 48c1e706 498dbc3f'+d(CAP))
    h('4c3927');j('0f85','c_denied')
    h('48394708');j('0f85','c_denied')
    h('498b4668 48394710');j('0f85','c_denied')
    h('48837f2001');j('0f85','c_denied')
    for op,right,name in ((0x23,1,'c_use'),(0x24,2,'c_poll'),(0x25,8,'c_decide'),(0x26,4,'c_revoke')):
        skip='c_op_skip_'+str(op)
        h('49837e50'+f'{op:02x}');j('0f85',skip)
        h('48f74718'+d(right));j('0f84','c_denied')
        j('e9',name);L(skip)
    j('e9','c_denied')
    L('c_use');h('4883472801');j('0f82','panic');caller_row()
    h('4883471001');j('0f82','panic');h('31c0');j('e9','c_return')
    L('c_revoke');h('48c7472000000000 4883472801');j('0f82','panic')
    h('31c0');j('e9','c_return')
    L('c_poll');inc(E+40)
    cmp(E,1,'85','c_no_event');load(TICK);h('493b87'+d(E+24));j('0f83','c_no_event')
    load(E+16);h('49894668');load(E+8);j('e9','c_return')
    L('c_no_event');h('31c0');j('e9','c_return')
    L('c_decide')
    cmp(E,1,'85','c_denied')
    load(TICK);h('493b87'+d(E+24));j('0f83','c_denied')
    h('498b4658 493b87'+d(E+8));j('0f85','c_denied')
    h('498b4670 4883f801');j('0f87','c_denied')
    h('4885c0');j('0f84','c_quarantine')
    # Kernel enforces upper safety bound but never selects restart itself.
    cmp(record(2)+32,2,'83','c_denied')
    setv(E,2);j('e9','c_decision_ok')
    L('c_quarantine');setv(E,3)
    L('c_decision_ok');save(E+64);inc(E+32);h('31c0');j('e9','c_return')
    L('c_denied')
    caller_row();h('4883471801');j('0f82','panic')
    h('49837e5025');j('0f85','c_deny_return')
    inc(E+48)
    L('c_deny_return');h('48c7c0f3ffffff')
    L('c_return');h('49894650 415d 415c 5d c3')
    L('b_tick')
    h('9c fa 53 55 4154 4155 4156 4157')
    load(TICK);h('493b87'+d(J+24));j('0f84','c_tick_end')
    save(J+24);inc(J+32);cmp(A+8,0);call('app_slice');cmp(A+8,0)
    for i in range(3):
        r=R+i*256;g=record(i);root=ROOTS+i*STEP;skip='c_next_'+str(i)
        cmp(r,4,'84','c_fault_'+str(i))
        cmp(r,3,'85',skip);j('e9','c_retire_'+str(i))
        L('c_fault_'+str(i));inc(g+48)
        L('c_retire_'+str(i));cmp(g+8,0);setv(g+8,1);setv(cap(i)+32,0)
        if i==1:setv(cap(3)+32,0)
        for src,dst in ((r+0x30,g+56),(r+0x38,g+64),(r+0x40,g+72),(private(i)+0x40,g+80),(r,g+88),(TICK,g+96)):
            load(src);save(dst)
        setv(J+16,1<<i);call('loader_cleanup');cmp(C+40,1);cmp(C+48,1<<i)
        h('498dbf'+d(root)+'31c0 b9'+d(STEP//8)+'f348af');j('0f85','panic')
        inc(g+40);h('4983a7'+d(C+8)+f'{255^(1<<i):02x}'+'49ff8f'+d(C+16))
        setv(C+40,0);setv(C+48,0)
        clear(C+64+i*32,4);clear(r,32);clear(S+0x100+i*64,8);mask_sync()
        if i==2:
            cmp(g+88,4,'85',skip);cmp(E,0)
            load(g);save(E+8);load(g+56);save(E+16)
            load(TICK);h('4883c064');j('0f82','panic');save(E+24)
            inc(E+72);setv(E,1) # just notification; isolated policy must authorize
        L(skip)
    cmp(E,0,'84','c_tick_end')
    cmp(E,1,'85','c_resolved')
    load(TICK);h('493b87'+d(E+24));j('0f82','c_tick_end')
    inc(E+80);setv(E,0);j('e9','c_tick_end') # missing/crashed/slow policy: fail closed
    L('c_resolved')
    cmp(E,3,'84','c_consume')
    cmp(E,2)
    g=record(2);r=R+512;root=ROOTS+2*STEP
    cmp(g+8,1);cmp(cap(2)+32,0);cmp(g+32,2,'83','panic')
    load(g);h('493b87'+d(E+8));j('0f85','panic')
    setv(J+16,4);inc(g);inc(g+32);call('loader_init')
    h('41f787'+d(C+8)+d(4));j('0f84','c_consume')
    mask_sync();load(g);save(private(2));save(cap(2)+16)
    setv(r,1);h('498d87'+d(root));save(r+8)
    for off,val in ((0xc8,VA),(0xe0,VA+0x4000)):
        h('48b8'+q(val));save(r+off)
    for off,val in ((0xd0,0x33),(0xd8,0x202),(0xe8,0x2b)):setv(r+off,val)
    setv(g+8,0);setv(cap(2)+32,1)
    L('c_consume');inc(E+56);setv(E,0)
    L('c_tick_end');h('415f415e415d415c5d5b9d');j('e9','svc_step')
def image(mode='normal'):
    assert mode in ('normal','exhaust','spin','deny','overrequest','policyfault','revoke','stall')
    old=(k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit)
    def svc(a):old[2](Dispatch(a));supervisor(a)
    def ro(a,base,**kw):
        out=bytearray()
        for i,p in enumerate(packages(mode)):a.labels[f'app_package_{i}']=base+len(out);out.extend(p)
        return bytes(out)
    try:
        k.loader.emit=b.persistent_loader.emit;k.app_scheduler.emit=lambda a:b.persistent_scheduler.emit(Scheduler(a))
        k.apps.emit=svc;k.app_session=lambda a:b.session(Session(a));k.apps.rodata=ro
        k.resident.emit=lambda a,m,r:old[5](b.Resident(a),m,r)
        return k.image()
    finally:k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit=old
if __name__=='__main__':
    import argparse,hashlib
    p=argparse.ArgumentParser();p.add_argument('--mode',default='normal');p.add_argument('--output',type=Path)
    args=p.parse_args();raw,_=image(args.mode)
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True);(args.output/'BOOTX64.EFI').write_bytes(raw)
        for i,pkg in enumerate(packages(args.mode)):(args.output/f'app{i}.pza').write_bytes(pkg)
    print(args.mode,len(raw),hashlib.sha256(raw).hexdigest())
