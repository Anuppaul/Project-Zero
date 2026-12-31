"""External literal-byte layout of R32-B persistent isolated services."""
from pathlib import Path
import sys,struct,importlib.util
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('r32b_base',ROOT/'os31k/layout.py')
k=importlib.util.module_from_spec(spec);spec.loader.exec_module(k)
import persistent_loader,persistent_scheduler
J=0x38b000;C=0x38a000;A=0x373000;R=0x374000;S=0x38c000
ROOTS=0x375000;STEP=0x7000;VA=0x8000000000;U=VA+0x1000
TICK=0x134108
def d(x):return struct.pack('<I',x&0xffffffff).hex()
def q(x):return struct.pack('<Q',x&((1<<64)-1)).hex()
def record(i):return J+0x100+i*0x80
def private(i):return ROOTS+i*STEP+0x4000
def program(i,mode='normal'):
    """Immutable byte programs. All branches use external displacement fixups."""
    b=bytearray();labels={};refs=[]
    def h(s):b.extend(bytes.fromhex(s))
    def L(s):labels[s]=len(b)
    def br(op,s):h(op);refs.append((len(b),s,1));h('00')
    def rip(s):h('488d35');refs.append((len(b),s,4));h('00000000')
    def check(x):
        if -128<=x<=127:h('4883f8'+f'{x&255:02x}')
        else:h('48ba'+q(x)+'4839d0')
        br('75','bad')
    def req(op,x,y):h(f'6a{op:02x}58 6a{x:02x}5a 6a{y:02x}59 cd80')
    def loop():
        L('loop')
        # Both memory and nonvolatile register plus stack survive every slice.
        h('48ff c3 48ff4740 483b5f40');br('75','bad')
        h('48813c2478563412');br('75','bad')
        h('6a0158 cd80');check(0)
    h('48bf'+q(U)+' 6878563412 31db')
    if i in (0,1):
        blob=k.apps.SAMPLE if i==0 else struct.pack('<5I',*k.apps.NUMBERS)
        rip('data');h(f'6a{len(blob):02x}59 f3a4 4883ef{len(blob):02x}')
        req(0x20 if i==0 else 0x21,0,len(blob) if i==0 else 5)
        check(k.apps.EXPECTED[i]);h('4889c2 31c9 6a2258 cd80');check(0)
        # A valid running task cannot use another subject's grant.
        req(0x23,1,2);check(-13)
        if i==0:req(0x23,1,i);check(0)
        # The scheduler restores all saved user GPRs across each trap.
        loop();br('eb','loop')
        L('bad');h('0f0b');L('data');b.extend(blob)
    else:
        h('48837f0800');br('75','bad')
        h('488b17 4883fa01');br('74','first')
        h('48ffca b902000000 b823000000 cd80');check(-13)
        L('first');h('488b17 b902000000 b823000000 cd80');check(0)
        h('48c7470834120000')
        if mode=='spin':
            h('48833f01');br('75','loop')
            L('spin');h('f390');br('eb','spin')
        loop()
        if mode!='spin':
            if mode=='normal':
                h('48833f01');br('75','loop')
            h('4883fb18');br('72','loop')
            if mode=='finish':h('6a0258 cd80')
            L('fault');h('0f0b')
        else:br('eb','loop')
        L('bad');h('0f0b')
    for at,l,n in refs:
        delta=labels[l]-at-n
        if n==1:assert -128<=delta<=127,(i,l,delta);b[at]=delta&255
        else:struct.pack_into('<i',b,at,delta)
    assert len(b)<=160,(i,len(b))
    return bytes(b),labels
def packages(mode='normal'):
    out=[]
    for i in range(3):
        b,_=program(i,mode);out.append(struct.pack('<8s6I',b'PZAPP001',1,i,k.apps.RIGHTS[i],len(b),0,0)+b+bytes(160-len(b)))
    return out
class Dispatch:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def l(self,n):
        self.a.l(n)
        if n=='app_service_core':
            self.a.h('49837e5023');self.a.r('0f84','b_grant')
class Resident:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def r(self,op,n):self.a.r(op,'b_tick' if op=='e8' and n=='svc_step' else n)
def session(a):
    h,L,j=a.h,a.l,a.r
    L('app_session');h('4883ec08')
    h('4983bf'+d(J)+'00');j('0f85','panic')
    h('48b8'+b'PZPSVC01'.hex()+'498987'+d(J))
    h('49c787'+d(J+16)+d(7))
    for n in ('loader_init','app_service_init'):
        j('e8',n);h('4885c0');j('0f85','panic')
    # No user executes before PZLIVE02. Seed only successfully admitted slots.
    for i in range(3):
        h('41f787'+d(C+8)+d(1<<i));j('0f84','b_boot_skip_'+str(i))
        for off in (record(i),private(i)):
            h('49c787'+d(off)+d(1))
        j('e9','b_boot_next_'+str(i))
        L('b_boot_skip_'+str(i));h('49c787'+d(record(i)+8)+d(1))
        L('b_boot_next_'+str(i))
    j('e8','app_task_run');h('4885c0');j('0f85','panic')
    h('31c0 4883c408 c3')
    # Preserve legacy boot diagnostic: zero completions at readiness,
    # indexed by currently admitted count. This is not a service manager UI.
    L('app_summary_select')
    h('498b8710a03800 4885c0');j('0f84','app_no_summary')
    h('4883f803');j('0f87','panic')
    h('488d048500000000 486bc00a');j('488d35','app_status_strings')
    h('4801c6 b801000000 c3')
    L('app_no_summary');h('31c0 c3')
    L('app_summary_serial');h('4883ec08');j('e8','app_summary_select')
    h('4883f801');j('0f85','app_summary_exit')
    h('41b80a000000');j('e8','console_tx');j('e9','app_summary_exit')
    L('app_summary_draw');h('4883ec08');j('e8','app_summary_select')
    h('4883f801');j('0f85','app_summary_exit')
    h('b820010000 ba04000000 b908000000 41b8a6000000 41b9adc75800 41ba432f1900 41bb30000000')
    j('e8','text_draw')
    L('app_summary_exit');h('4883c408 c3')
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
        load(C+8);save(A+0x88)
        load(C+16);save(A+0x90)
    L('b_grant')
    # This is reached only after original caller/CR3/record authentication.
    h('48b8'+b'PZPSVC01'.hex()+'493987'+d(J));j('0f85','panic')
    h('4c89e7 48c1e707 498dbc3f'+d(J+0x100))
    h('4d396660');j('0f85','b_denied') # requested object == authenticated slot
    h('48837f0800');j('0f85','b_denied')
    h('498b4668 483b07');j('0f85','b_denied')
    h('4883471001');j('0f82','panic')
    h('31c0');j('e9','b_grant_return')
    L('b_denied');h('4883471801');j('0f82','panic')
    h('48c7c0f3ffffff')
    L('b_grant_return');h('49894650 415d 415c 5d c3')
    L('b_tick')
    h('9c fa 53 55 4154 4155 4156 4157')
    load(TICK);h('493b87'+d(J+24));j('0f84','b_tick_end')
    save(J+24);inc(J+32)
    cmp(A+8,0);call('app_slice');cmp(A+8,0)
    for i in range(3):
        r=R+i*256;g=record(i);root=ROOTS+i*STEP;skip='b_next_'+str(i);retire='b_retire_'+str(i)
        cmp(r,4,'84','b_fault_'+str(i))
        cmp(r,3,'85',skip);j('e9',retire)
        L('b_fault_'+str(i));inc(g+48)
        L(retire)
        # Faulted or completed task is no longer runnable. Close generation
        # before revoking exactly this slot's aliases.
        cmp(g+8,0);setv(g+8,1)
        for src,dst in ((r+0x30,g+56),(r+0x38,g+64),(r+0x40,g+72),(private(i)+0x40,g+80),(r,g+88),(TICK,g+96)):
            load(src);save(dst)
        setv(J+16,1<<i)
        call('loader_cleanup');cmp(C+40,1);cmp(C+48,1<<i)
        h('498dbf'+d(root)+'31c0 b9'+d(STEP//8)+'f348af');j('0f85','panic')
        inc(g+40)
        # Remove only this slot from metadata, then optionally readmit it.
        h('4983a7'+d(C+8)+f'{255^(1<<i):02x}'+'49ff8f'+d(C+16))
        setv(C+40,0);setv(C+48,0)
        clear(C+64+i*32,4);clear(r,32);clear(S+0x100+i*64,8)
        mask_sync()
        cmp(g+88,4,'85',skip) # normal completion remains retired
        cmp(g+32,2,'83',skip) # bounded retries: quarantine on third failure
        inc(g);inc(g+32)
        call('loader_init')
        h('41f787'+d(C+8)+d(1<<i));j('0f84',skip) # missing/altered on re-admit: closed
        mask_sync()
        # Slot fresh page validated by loader. Only generation bootstrap set.
        load(g);save(private(i))
        setv(r,1)
        h('498d87'+d(root));save(r+8)
        for off,val in ((0xc8,VA),(0xe0,VA+0x4000)):
            h('48b8'+q(val));save(r+off)
        for off,val in ((0xd0,0x33),(0xd8,0x202),(0xe8,0x2b)):setv(r+off,val)
        setv(g+8,0)
        L(skip)
    L('b_tick_end')
    h('415f415e415d415c5d5b9d');j('e9','svc_step')
def image(mode='normal'):
    assert mode in ('normal','spin','exhaust','finish')
    old=(k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit)
    def svc(a):old[2](Dispatch(a));supervisor(a)
    def ro(a,base,mode_unused='fault',**kw):
        out=bytearray()
        for i,b in enumerate(packages(mode)):a.labels[f'app_package_{i}']=base+len(out);out.extend(b)
        return bytes(out)
    try:
        k.loader.emit=persistent_loader.emit;k.app_scheduler.emit=persistent_scheduler.emit
        k.apps.emit=svc;k.app_session=session;k.apps.rodata=ro
        k.resident.emit=lambda a,m,r:old[5](Resident(a),m,r)
        return k.image()
    finally:k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit=old
if __name__=='__main__':
    import argparse,hashlib
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=('normal','exhaust','spin','finish'),default='normal');p.add_argument('--output',type=Path)
    args=p.parse_args();b,_=image(args.mode)
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        (args.output/'BOOTX64.EFI').write_bytes(b)
        for i,pkg in enumerate(packages(args.mode)):(args.output/f'app{i}.pza').write_bytes(pkg)
    print(args.mode,len(b),hashlib.sha256(b).hexdigest())
