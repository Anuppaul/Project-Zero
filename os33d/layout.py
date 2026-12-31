"""R33-D native image placement, using the verified R33-B2 resident architecture."""
from pathlib import Path
import sys,struct,importlib.util
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from registry_abi import *
import registry,registry_loader,registry_runtime,registry_scheduler,registry_block
spec=importlib.util.spec_from_file_location('r33b2_registry_base',ROOT/'os33b2/layout.py')
prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
k=prev.k

# Qualification programs use the public registry INT80 operations.
ALPHA=0x10243;BETA=0x214365;GAMMA=0x762549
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
}
MODES=tuple(CASES)
def manager(mode):
    raw=bytearray();refs=[]
    def h(s):raw.extend(bytes.fromhex(s))
    h('48bf'+q(U)+'6878563412 6a0459 6a015a')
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
    worker=prev.boot_packages('no_launch')[0];code=manager(mode)
    return [worker,struct.pack('<8s6I',b'PZAPP001',1,1,k.apps.RIGHTS[1],len(code),0,0)+code+bytes(160-len(code))]
class Session:
    def __init__(self,a):self.a=a;self.pending=False
    def __getattr__(self,n):return getattr(self.a,n)
    def l(self,n):
        self.a.l(n)
        if n=='app_session':self.pending=True
    def h(self,s):
        if self.pending:
            assert s=='4883ec08';self.a.h(s);self.a.r('e8','reg_mount');self.a.h('4885c0');self.a.r('0f85','panic');self.pending=False;return
        if s=='49c787'+d(cap(4)+24)+d(122):s='49c787'+d(cap(4)+24)+d(2042)
        self.a.h(s)
def image(modulus,mode='install'):
    assert mode in MODES
    old=(k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit,k.DATA,k.block.emit)
    def svc(a):
        prev.apps_pool.emit(prev.Dispatch(a));registry.emit(a,modulus);registry_runtime.emit(a)
    def ro(a,base,**kw):
        out=bytearray()
        for i,p in enumerate(boot_packages(mode)):
            a.labels[f'app_package_{i}']=base+len(out);out.extend(p)
        return bytes(out)
    try:
        k.loader.emit=registry_loader.emit;k.app_scheduler.emit=registry_scheduler.emit;k.apps.emit=svc
        k.app_session=lambda a:prev.session(Session(a));k.apps.rodata=ro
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
