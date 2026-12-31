"""R33-F native image placement, using the verified R33-B2 resident architecture."""
from pathlib import Path
import sys,struct,importlib.util
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from registry_abi import *
import frames,services,registry,registry_loader,registry_runtime,registry_scheduler,registry_block
spec=importlib.util.spec_from_file_location('r33b2_registry_base',ROOT/'os33b2/layout.py')
prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
k=prev.k

# Qualification programs use the public registry INT80 operations.
ALPHA=0x4ffe;BETA=0x4fff;GAMMA=0x5000
A1=(0x27,ALPHA,2);B2=(0x27,BETA,3);B1=(0x27,BETA,2)
def imp(name,want=0):return (0x2a,name,want)
def policy(name,want=0):return (0x2d,name,want)
CASES={
    'install':[policy('keys0001'),imp('alpha001'),imp('beta0001'),imp('gamma001'),A1,B2],
    'reboot':[A1,B2],
    'enumerate':[(0x2e,0,ALPHA),(0x2e,1,BETA),(0x2e,2,GAMMA),(0x2e,3,0),(0x2e,32,-13),(0x27,GAMMA,2)],
    'rotate':[policy('keys0002'),imp('oldkey02',-13),imp('beta0002'),A1,B2],
    'revoke':[A1,B2,'wait',policy('keys0003'),(0x27,ALPHA,-13),(0x27,GAMMA,-13)],
    'revoked':[(0x27,ALPHA,-13),imp('oldkey02',-13),policy('keys0002',-116),policy('unrevoke',-13),B1],
    'reject':[policy('wrongkey',-74),imp('badentry',-74),imp('badflags',-74),imp('badsig01',-74),imp('badbound',-74),B1],
    'replace':[imp('alpha002'),imp('alpha002',-116),A1,B2],
    'uninstall':[A1,B2,'wait',(0x2b,ALPHA,-13),'close',(0x2b,ALPHA,0),(0x27,ALPHA,-2)],
    'restore':[imp('alpha002',-116),imp('alpha003'),A1,B2],
    'missing':[imp('nothere0',-2),imp('badident',-74),B1],
    'corrupt':[(0x27,ALPHA,-74),B1],
    'closed':[(0x27,ALPHA,-5),imp('alpha002',-5)],
    'keycheck':[policy('duplkeys',-74),policy('swapkeys',-13),B1],
    'query':[(0x2c,ALPHA,3),(0x2c,BETA,1),(0x2c,GAMMA,3),(0x2c,0x654321,-2),B1],
    'capacity':[imp('gamma001'),imp('alpha001',-28),(0x2e,31,GAMMA),(0x27,GAMMA,2)],
    'discover':[policy('keys0001'),imp('incoming'),(0x2e,0,None),(0x27,None,2)],
    'mount':[],
    'expand':[imp(f'scale{i:03d}') for i in range(1,5)],
    'more':[imp(f'scale{i:03d}') for i in range(5,9)],
    'last':[imp(f'scale{i:03d}') for i in range(9,13)],
    'heap_limit':[policy('keys0001'),imp('heapfail'),A1],
    'churn':[policy('keys0001'),imp('heaploop'),A1],
    'pressure':[A1,(0x27,BETA,-12)],
    'fault':[imp('fault001'),A1,(0x27,0x5100,3),'wait'],
    'full':[], 'reuse':[], 'shrink':[],
    'advance':[policy('keys0002')],
    'samebody':[(0x27,ALPHA,-74)],
    'witness':[(0x27,ALPHA,None)],
    'rollback':[(0x27,ALPHA,None)],
    'oversize':[imp('badlimit',-74)],
}
MODES=tuple(CASES)
def manager(mode):
    raw=bytearray();refs=[]
    def h(s):raw.extend(bytes.fromhex(s))
    h('48bf'+q(U)+'6878563412 6a1059 6a015a')
    def check(n):
        h('4883f8'+f'{n&255:02x}'+'7500');refs.append(len(raw)-1)
    if mode in ('full','reuse','shrink'):
        h('bbfe4f0000 bd02000000');start=len(raw)
        h('6a2758cd80 4839e8 7500');refs.append(len(raw)-1)
        h('ffc3 ffc5 83fd10 7200');raw[-1]=(start-len(raw))&255
        h('6a2758cd80');check(-11)
        h('6a105d 6a0158cd80 48ffcd 75f6 6a015e')
        if mode=='reuse':
            h('6a045b 6a2858cd80');check(0)
            h('bb0c500000 6a2758cd80');check(4)
            h('6a045b 6a2858cd80');check(-13)
        if mode=='shrink':
            h('6a0f5b');start=len(raw)
            h('6a2858cd80');check(0)
            h('ffcb 83fb02 7300');raw[-1]=(start-len(raw))&255
    for item in CASES[mode]:
        if item=='wait':
            h('6a105d 6a0158cd80 48ffcd 75f6');continue
        if item=='close':h('6a015e');item=(0x28,2,0)
        op,arg,want=item
        if isinstance(arg,str):
            assert len(arg)==8
            h('48bb'+arg.encode().hex())
        elif arg is None:h('4889c3')  # launch enumerated identity
        else:h('bb'+d(arg))
        h('6a'+f'{op:02x}'+'58cd80')
        if want is None:
            if mode in ('witness','rollback'):h('48894750')
            h('6a015a');continue
        h('4883f8'+f'{want&255:02x}' if -128<=want<=127 else '483d'+d(want))
        h('7500');refs.append(len(raw)-1)
        if op in (0x2c,0x2e):h('6a015a')
    h('c6474801 48ff4740 6a0158cd80 ebf5')
    for pos in refs:
        assert len(raw)-pos-1<128,(mode,len(raw));raw[pos]=len(raw)-pos-1
    h('0f0b');assert len(raw)<=160,(mode,len(raw))
    return bytes(raw)
def boot_packages(mode):
    worker=prev.boot_packages('no_launch')[0].replace(bytes.fromhex('6a0459cd80'),bytes.fromhex('6a1059cd80'));code=manager(mode)
    return [worker,struct.pack('<8s6I',b'PZAPP001',1,1,k.apps.RIGHTS[1],len(code),0,0)+code+bytes(160-len(code))]
def session(a):
    h,L,j=a.h,a.l,a.r
    L('app_session');h('4883ec08');j('e8','reg_mount');h('4885c0');j('0f85','panic')
    for off in (J+40,J+48):h('49c787'+d(off)+d(2))
    h('4983bf'+d(J)+'00');j('0f85','panic')
    h('48b8'+b'PZPSVC01'.hex()+'498987'+d(J))
    h('49c787'+d(J+16)+d(3))
    for n in ('loader_init','app_service_init'):
        j('e8',n);h('4885c0');j('0f85','panic')
    h('498b87'+d(C+16)+'498987'+d(D+80))
    for i in range(N):
        if i>=2:
            h('49c787'+d(record(i)+8)+d(1));continue
        h('41f787'+d(C+8)+d(1<<i));j('0f84','boot_skip'+str(i))
        for off in (record(i),private(i)):h('49c787'+d(off)+d(1))
        for obj in ((i,16) if i==1 else (i,)):
            for off,val in ((0,i),(8,obj),(16,1),(24,2042 if obj==16 else 5),(32,1)):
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
def image(modulus,mode='install'):
    assert mode in MODES
    old=(k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit,k.DATA,k.block.emit)
    def svc(a):
        services.emit(prev.Dispatch(a));registry.emit(a,modulus);registry_runtime.emit(a)
        frames.emit(a,{"pressure":31,"heap_limit":13}.get(mode,434))
    def ro(a,base,**kw):
        out=bytearray()
        for i,p in enumerate(boot_packages(mode)):
            a.labels[f'app_package_{i}']=base+len(out);out.extend(p)
        return bytes(out)
    try:
        k.loader.emit=registry_loader.emit;k.app_scheduler.emit=registry_scheduler.emit;k.apps.emit=svc
        k.app_session=session;k.apps.rodata=ro
        k.resident.emit=lambda a,m,r:old[5](prev.prev.a.b.Resident(a),m,r);k.DATA=SIZE
        k.block.emit=registry_block.emit
        return k.image()
    finally:k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit,k.DATA,k.block.emit=old

if __name__=='__main__':
    import argparse,hashlib
    cli=argparse.ArgumentParser()
    cli.add_argument('--modulus',type=Path,required=True)
    cli.add_argument('--mode',choices=MODES,default='reboot')
    cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args();raw,_=image(args.modulus.read_bytes(),args.mode)
    args.output.write_bytes(raw);print(len(raw),hashlib.sha256(raw).hexdigest())
