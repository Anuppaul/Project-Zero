"""R33-B2 external direct-byte image layout for a two-slot runtime pool."""
from pathlib import Path
import sys,struct,importlib.util
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from abi import *
import loader_pool,scheduler_pool,apps_pool,manifest_pool,runtime_pool
spec=importlib.util.spec_from_file_location('r33b_previous',ROOT/'os33b/layout.py')
prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
k=prev.k
def program_manager(mode):
    raw=bytearray();labels={};refs=[]
    def h(s):raw.extend(bytes.fromhex(s))
    def L(n):labels[n]=len(raw)
    def br(op,n):h(op);refs.append((len(raw),n));h('00')
    def req(op):h(f'6a{op:02x}58cd80')
    def ck(n):h('4883f8'+f'{n&255:02x}');br('75','bad')
    def id(n):h('bb'+d(n))
    def slot(n):h(f'6a{n:02x}5b')
    h('48bf'+q(U)+'6878563412 6a0459 6a015a')
    first,second=(0x1002,0x1001) if mode=='reverse' else (0x1001,0x1002)
    if mode=='no_launch':pass
    elif mode=='reject_a':
        id(first);req(0x27);ck(2)
        slot(2);req(0x29);ck(0);h('4883fa03');br('75','bad')
        h('6a015a');id(second);req(0x27);ck(2)
    elif mode=='reject_b':
        id(first);req(0x27);ck(2)
        id(second);req(0x27);ck(3)
        slot(3);req(0x29);ck(0);h('4883fa03');br('75','bad')
        h('6a015a')
    else:
        id(first);req(0x27);ck(2)
        if mode not in ('fault','quarantine'):
            req(0x27);ck(-13)
        id(second);req(0x27);ck(3)
        if mode in ('fault','quarantine'):
            L('poll');h('48ff4740 6a015a');req(0x24)
            h('4885c0');br('74','poll')
            h('4983f806');br('75','bad')
            h('4889c3 4889d6 6a015a')
            h('41b8'+d(0 if mode=='quarantine' else 1));h('48ffc6');req(0x25);ck(-13);h('48ffce');req(0x25);ck(0)
            br('eb','poll')
        elif mode in ('stall','exit'):pass
        else:
            req(0x27);ck(-11)
            h('6a105d');L('wait');req(1);h('48ffcd');br('75','wait')
            slot(2);h('6a015e');req(0x28);ck(0)
            if mode=='close':req(0x28);ck(-13)
            if mode!='close':
                id(first);req(0x27);ck(2)
                slot(2);req(0x28);ck(-13)
    h('c6474801');L('idle');h('48ff4740');req(1);br('eb','idle')
    L('bad');h('0f0b')
    for pos,n in refs:
        delta=labels[n]-pos-1;assert -128<=delta<=127,(mode,n,delta);raw[pos]=delta&255
    assert len(raw)<=160,(mode,len(raw))
    return bytes(raw)
def boot_packages(mode):
    worker,_=prev.a.program(0)
    old=bytes.fromhex('6a27586a015a6a0359cd80');assert worker.count(old)==1
    worker=worker.replace(old,bytes.fromhex('6a27586a015a6a0459cd80'))
    return [struct.pack('<8s6I',b'PZAPP001',1,i,k.apps.RIGHTS[i],len(code),0,0)+code+bytes(160-len(code)) for i,code in enumerate((worker,program_manager(mode)))]
def package(identity,version,rights,fault=False,finish=False):
    raw=bytearray();labels={};refs=[]
    def h(s):raw.extend(bytes.fromhex(s))
    def L(n):labels[n]=len(raw)
    def br(op,n):h(op);refs.append((len(raw),n));h('00')
    def ck(n):h('4883f8'+f'{n&255:02x}');br('75','bad')
    h('48bf'+q(U)+'6878563412 31db')
    # Real caller's slot/generation; then cross-slot and stale use denied.
    h('488b17 488b4f10 6a2358cd80');ck(0)
    h('83f101 6a2358cd80');ck(-13)
    h('48833f01');br('74','fresh')
    h('488b17 48ffca 488b4f10 6a2358cd80');ck(-13)
    L('fresh')
    h('31c9 31d2 6a2058cd80');ck(0 if rights&1 else -13)
    h('31c9 31d2 6a2158cd80');ck(-13)
    h('31c9 6a2a5a 6a2258cd80');ck(0 if rights&4 else -13)
    L('loop');h('48ffc3 48ff4740 483b5f40');br('75','bad')
    h('6a0158cd80')
    if fault:h('48833f0175084883fb1872020f0b')
    if finish:h('4883fb1872056a0258cd80')
    br('eb','loop');L('bad');h('0f0b')
    for pos,n in refs:
        delta=labels[n]-pos-1;assert -128<=delta<=127,(identity,n,delta);raw[pos]=delta&255
    assert len(raw)<=160,(identity,len(raw))
    return struct.pack('<8s6I',b'PZAPP002',2,identity,rights,len(raw),version,0)+raw+bytes(160-len(raw))
def session(a):
    h,L,j=a.h,a.l,a.r
    L('app_session');h('4883ec08')
    h('4983bf'+d(J)+'00');j('0f85','panic')
    h('48b8'+b'PZPSVC01'.hex()+'498987'+d(J))
    h('49c787'+d(J+16)+d(3))
    for n in ('loader_init','app_service_init'):
        j('e8',n);h('4885c0');j('0f85','panic')
    h('498b87'+d(C+16)+'498987'+d(D+80))
    for i in range(N):
        h('41f787'+d(C+8)+d(1<<i));j('0f84','boot_skip'+str(i))
        for off in (record(i),private(i)):h('49c787'+d(off)+d(1))
        for obj in ((i,4) if i==1 else (i,)):
            for off,val in ((0,i),(8,obj),(16,1),(24,122 if obj==4 else 5),(32,1)):
                h('49c787'+d(cap(obj)+off)+d(val))
        j('e9','boot_next'+str(i))
        L('boot_skip'+str(i));h('49c787'+d(record(i)+8)+d(1))
        L('boot_next'+str(i))
    j('e8','app_task_run');h('4885c0');j('0f85','panic');h('31c0 4883c408 c3')
    # Startup diagnostic remains boot cohort count, not live task manager.
    L('app_summary_select');h('498b87'+d(D+80)+'4885c0');j('0f84','app_no_summary')
    h('4883f803');j('0f87','panic')
    h('488d048500000000 486bc00a');j('488d35','app_status_strings')
    h('4801c6 b801000000 c3')
    L('app_no_summary');h('31c0 c3')
    L('app_summary_serial');h('4883ec08');j('e8','app_summary_select');h('4883f801');j('0f85','app_summary_exit')
    h('41b80a000000');j('e8','console_tx');j('e9','app_summary_exit')
    L('app_summary_draw');h('4883ec08');j('e8','app_summary_select');h('4883f801');j('0f85','app_summary_exit')
    h('b820010000 ba04000000 b908000000 41b8a6000000 41b9adc75800 41ba432f1900 41bb30000000')
    j('e8','text_draw')
    L('app_summary_exit');h('4883c408 c3')
class Dispatch:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def l(self,n):
        self.a.l(n)
        if n=='app_service_core':
            self.a.h('49837e5023');self.a.r('0f83','c_capability')
def image(modulus,mode='cycle'):
    old=(k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit,k.DATA)
    def svc(a):
        apps_pool.emit(Dispatch(a));manifest_pool.emit(a,modulus);runtime_pool.emit(a)
    def ro(a,base,**kw):
        out=bytearray()
        for i,p in enumerate(boot_packages(mode)):
            a.labels[f'app_package_{i}']=base+len(out);out.extend(p)
        return bytes(out)
    try:
        k.loader.emit=loader_pool.emit;k.app_scheduler.emit=scheduler_pool.emit
        k.apps.emit=svc;k.app_session=session;k.apps.rodata=ro
        k.resident.emit=lambda a,m,r:old[5](prev.a.b.Resident(a),m,r);k.DATA=SIZE
        return k.image()
    finally:k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit,k.DATA=old

if __name__=='__main__':
    import argparse,hashlib
    cli=argparse.ArgumentParser();cli.add_argument('--modulus',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True)
    cli.add_argument('--mode',choices=('cycle','reverse','close','fault','quarantine','stall','exit','reject_a','reject_b','no_launch'),default='cycle')
    args=cli.parse_args();raw,_=image(args.modulus.read_bytes(),args.mode)
    args.output.write_bytes(raw);print(len(raw),hashlib.sha256(raw).hexdigest())
