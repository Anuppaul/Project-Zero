"""R33-C native image placement, using the verified R33-B2 resident architecture."""
from pathlib import Path
import sys,struct,importlib.util
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from registry_abi import *
import registry,registry_loader,registry_runtime,registry_scheduler,registry_block
spec=importlib.util.spec_from_file_location('r33b2_registry_base',ROOT/'os33b2/layout.py')
prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
k=prev.k

def manager(mode):
    raw=bytearray();labels={};refs=[]
    def h(s):raw.extend(bytes.fromhex(s))
    def L(n):labels[n]=len(raw)
    def br(op,n):h(op);refs.append((len(raw),n));h('00')
    def req(op):h(f'6a{op:02x}58cd80')
    def ck(n):h('483d'+d(n));br('75','bad')
    def ident(n):h('bb'+d(n))
    def op(n,id,want):ident(id);req(n);ck(want)
    h('48bf'+q(U)+'6878563412 6a0459 6a015a')
    if mode=='install':
        op(0x2a,0x1001,0);op(0x2a,0x1002,0)
        op(0x27,0x1001,2);op(0x27,0x1002,3)
        op(0x2b,0x1001,-13)
    elif mode=='launch':
        op(0x27,0x1001,2);op(0x27,0x1002,3)
    elif mode=='live_upgrade':
        op(0x27,0x1001,2);op(0x27,0x1002,3)
        h('6a105d');L('wait');req(1);h('48ffcd');br('75','wait')
        h('6a025b 6a015e');req(0x28);ck(0)
        op(0x2a,0x1001,0);op(0x27,0x1001,2)
    elif mode in ('upgrade','reinstall'):
        op(0x2a,0x1001,0);op(0x27,0x1001,2);op(0x27,0x1002,3)
    elif mode in ('stale','invalid','rights'):
        op(0x2a,0x1001,-116 if mode=='stale' else -74)
        op(0x27,0x1001,2);op(0x27,0x1002,3)
    elif mode=='uninstall':
        op(0x2b,0x1001,0);op(0x27,0x1001,-2);op(0x27,0x1002,2)
    elif mode in ('tombstone','missing'):
        op(0x27,0x1001,-2);op(0x27,0x1002,2)
    elif mode=='tomb_stale':
        op(0x2a,0x1001,-116);op(0x27,0x1001,-2);op(0x27,0x1002,2)
    elif mode in ('query','query_tomb'):
        ident(0x1001);req(0x2c);ck(2 if mode=='query_tomb' else 1)
        h('4883fa03');br('75','bad')
        h('4983f8'+('00' if mode=='query_tomb' else '01'));br('75','bad')
        h('6a015a');op(0x27,0x1001,-2 if mode=='query_tomb' else 2)
        op(0x27,0x1002,2 if mode=='query_tomb' else 3)
    elif mode=='mount':pass
    else:raise ValueError(mode)
    h('c6474801');L('idle');h('48ff4740');req(1);br('eb','idle')
    L('bad');h('0f0b')
    for pos,n in refs:
        delta=labels[n]-pos-1;assert -128<=delta<=127,(mode,n,delta);raw[pos]=delta&255
    assert len(raw)<=160,(mode,len(raw))
    return bytes(raw)
MODES=('install','launch','upgrade','reinstall','stale','invalid','rights','uninstall','tombstone','tomb_stale','mount','missing','query','query_tomb','live_upgrade')
def boot_packages(mode):
    worker=prev.boot_packages('no_launch')[0];code=manager(mode)
    return [worker,struct.pack('<8s6I',b'PZAPP001',1,1,k.apps.RIGHTS[1],len(code),0,0)+code+bytes(160-len(code))]
def body(identity,version,rights,length=4096):
    # Original runtime code is relocated to a far offset inside the signed
    # code page. Its actual CPL3 service calls prove >192 bytes are loaded.
    raw=prev.package(identity,version,rights);n=struct.unpack_from('<I',raw,20)[0]
    code=raw[32:32+n];offset=3000 if identity==0x1001 else 2400
    # Additional actual attempt to mutate persistent registry must be denied
    # even using the manager's apparent object and epoch.
    prefix=bytes.fromhex('6a2a58 6a0459 6a015a bb01100000 cd80 4883f8f3 74020f0b')
    assert offset+len(prefix)+len(code)<=length<=4096
    executable=b'\xe9'+struct.pack('<i',offset-5)+b'\x90'*(offset-5)+prefix+code
    executable+=b'\xcc'*(length-len(executable))
    return struct.pack('<8s6I',b'PZAPP003',3,identity,rights,length,version,0)+executable+bytes(4096-length)
class Session:
    def __init__(self,a):self.a=a;self.pending=False
    def __getattr__(self,n):return getattr(self.a,n)
    def l(self,n):
        self.a.l(n)
        if n=='app_session':self.pending=True
    def h(self,s):
        if self.pending:
            assert s=='4883ec08';self.a.h(s);self.a.r('e8','reg_mount');self.a.h('4885c0');self.a.r('0f85','panic');self.pending=False;return
        if s=='49c787'+d(cap(4)+24)+d(122):s='49c787'+d(cap(4)+24)+d(1018)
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
    cli.add_argument('--mode',choices=MODES,default='launch')
    cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args();raw,_=image(args.modulus.read_bytes(),args.mode)
    args.output.write_bytes(raw);print(len(raw),hashlib.sha256(raw).hexdigest())
