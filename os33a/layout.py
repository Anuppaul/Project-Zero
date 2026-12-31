"""R33-A direct-byte runtime admission of a deferred authenticated package."""
from pathlib import Path
import sys,struct,importlib.util
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os32c'))
spec=importlib.util.spec_from_file_location('r32c_layout',ROOT/'os32c/layout.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
b,k=c.b,c.k
J,C,A,R,S,ROOTS,STEP,VA,U,TICK,E,CAP=c.J,c.C,c.A,c.R,c.S,c.ROOTS,c.STEP,c.VA,c.U,c.TICK,c.E,c.CAP
D=J+0x600
d,q,record,private,cap=c.d,c.q,c.record,c.private,c.cap
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime
def program(i,mode='cycle'):
    if i==0:
        raw,labels=c.program(0)
        old=bytes.fromhex('6a24586a015a6a0359cd80')
        assert raw.count(old)==1
        return raw.replace(old,bytes.fromhex('6a27586a015a6a0359cd80')),labels
    if i==2:return b.program(2,'finish') if mode=='exit' else c.program(2,'normal')
    if mode=='fault':
        # Manager launches generation 1 from empty slot before running the
        # existing isolated fault-policy loop. Relative internal branches remain valid.
        raw,labels=c.program(1,'normal')
        prefix=bytes.fromhex('31db 6a2758 6a015a 6a0359 cd80 4885c0 7402 0f0b')
        assert len(raw)+len(prefix)<=160
        return prefix+raw,{n:p+len(prefix) for n,p in labels.items()}
    if mode in ('no_launch','exit'):
        prefix='' if mode=='no_launch' else '31db 6a2758 6a015a 6a0359 cd80 4885c0 7402 0f0b'
        return bytes.fromhex(prefix+'48bf'+q(U)+'6878563412 48ff4740 6a0158cd80 ebf5'),{}
    raw=bytearray();labels={};refs=[]
    def h(s):raw.extend(bytes.fromhex(s))
    def L(n):labels[n]=len(raw)
    def br(op,n,size=1):h(op);refs.append((len(raw),n,size));raw.extend(bytes(size))
    def req(op):h(f'6a{op:02x}58');br('e8','syscall',4)
    def ck(n):h('4883f8'+f'{n&255:02x}');br('75','bad')
    h('48bf'+q(U)+'6878563412 31db')
    req(0x27);ck(0)
    if mode=='reject':
        req(0x29);ck(0);h('4883fa03');br('75','bad')
        req(0x27);ck(0);req(0x29);ck(0);h('4883fa03');br('75','bad')
        h('48c7474803000000')
    elif mode=='close':
        h('48ffc3');req(0x27);ck(-13) # duplicate launch while live
        h('48ffcb');req(0x28);ck(-13) # stale close
        h('48ffc3 6a085e');L('wait');h('6a0158cd80 48ffce');br('75','wait')
        req(0x28);ck(0);req(0x29);ck(1);h('4885d2');br('75','bad')
        h('48c7474801000000')
    else:
        h('48ffc3') # expected generation 1
        # Wait several native slices so worker actually runs before close.
        h('6a0a5e');L('wait');h('6a0158cd80 48ffce');br('75','wait')
        req(0x28);ck(0)
        req(0x29);ck(1);h('4885d2');br('75','bad')
        req(0x27);ck(0)
        req(0x28);ck(-13) # stale generation 1 cannot close generation 2
        req(0x29);ck(2)
        h('48c7474802000000')
    L('idle');h('48ff4740 6a0158cd80');br('eb','idle')
    L('syscall');h('6a015a 6a0359 cd80 c3')
    L('bad');h('0f0b')
    for at,n,size in refs:
        delta=labels[n]-at-size
        if size==1:assert -128<=delta<=127,(n,delta);raw[at]=delta&255
        else:struct.pack_into('<i',raw,at,delta)
    assert len(raw)<=160,(mode,len(raw))
    return bytes(raw),labels
def packages(mode='cycle'):
    out=[]
    for i in range(3):
        raw,_=program(i,mode)
        out.append(struct.pack('<8s6I',b'PZAPP001',1,i,k.apps.RIGHTS[i],len(raw),0,0)+raw+bytes(160-len(raw)))
    return out
class Loader:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def h(self,s):
        if s=='4983bf'+d(J+16)+'07':s='4983bf'+d(J+16)+'03'
        self.a.h(s)
class Scheduler:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def h(self,s):
        if s=='4983be'+d(0x50)+'23':s='4983be'+d(0x50)+'29'
        self.a.h(s)
class Session(c.Session):
    def h(self,s):
        if s=='49c787'+d(J+16)+d(7):s='49c787'+d(J+16)+d(3)
        self.a.h(s)
    def r(self,op,n):
        if op=='e8' and n=='app_task_run':
            # Exactly two boot identities; deferred slot remains ungranted.
            for i in (0,1,3):
                subject=i if i<3 else 1
                self.a.h('41f787'+d(C+8)+d(1<<subject));self.a.r('0f84','d_init_skip_'+str(i))
                for off,val in ((0,subject),(8,i),(16,1),(24,5 if i<3 else 122),(32,1)):
                    self.a.h('49c787'+d(cap(i)+off)+d(val))
                self.a.l('d_init_skip_'+str(i))
        self.a.r(op,n)
def image(mode='cycle'):
    assert mode in ('cycle','reject','fault','no_launch','close','exit')
    old=(k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit)
    # Pass an explicit layout namespace; importlib callers need not register modules.
    from types import SimpleNamespace
    ctx=SimpleNamespace(**{n:globals()[n] for n in ('J','C','A','R','S','ROOTS','STEP','VA','TICK','E','CAP','D','d','q','record','private','cap')})
    def svc(a):old[2](c.Dispatch(a));runtime.supervisor(a,ctx)
    def ro(a,base,**kw):
        out=bytearray()
        for i,p in enumerate(packages(mode)):a.labels[f'app_package_{i}']=base+len(out);out.extend(p)
        return bytes(out)
    try:
        k.loader.emit=lambda a:b.persistent_loader.emit(Loader(a));k.app_scheduler.emit=lambda a:b.persistent_scheduler.emit(Scheduler(a))
        k.apps.emit=svc;k.app_session=lambda a:b.session(Session(a));k.apps.rodata=ro
        k.resident.emit=lambda a,m,r:old[5](b.Resident(a),m,r)
        return k.image()
    finally:k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata,k.resident.emit=old
if __name__=='__main__':
    import argparse,hashlib
    p=argparse.ArgumentParser();p.add_argument('--mode',default='cycle');p.add_argument('--output',type=Path);args=p.parse_args()
    raw,_=image(args.mode)
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True);(args.output/'BOOTX64.EFI').write_bytes(raw)
        for i,pkg in enumerate(packages(args.mode)):(args.output/f'app{i}.pza').write_bytes(pkg)
    print(args.mode,len(raw),hashlib.sha256(raw).hexdigest())
