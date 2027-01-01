"""R43-P external fixture. Ordinary keys wait for completion unless testing overlap."""
import native43p as k
import lab43j as old
from lab43j import *
from contextlib import contextmanager
@contextmanager
def fixture(path,n=196613):
    with k.profile_memory(),patch.object(old,'j',k),old.fixture(path,n) as m:yield m
def settle(x,timeout=180):
    x.wait(lambda: not x.u(U+0xe10) and x.u(U+128)!=21,'job result',timeout)
    beat=x.u(U+64)
    x.wait(lambda:x.u(U+64)>=beat+3 and not x.u(U+0xe10) and x.u(U+128)!=21,'shell cycle',timeout)
@contextmanager
def live(m,*args,dual=True,depth=8,mirror_depth=None,**kwargs):
    launch=subprocess.Popen
    def attach(argv,**kw):
        if '-machine' in argv:
            argv=list(argv)
            for idx,opt in enumerate(argv):
                if opt.startswith('nvme,id=replacement,'):
                    argv[idx]=opt.replace('max_ioqpairs=4',f'max_ioqpairs={depth}')
                if dual and opt.startswith('nvme-ns,bus=replacement,drive=replica,'):
                    argv[idx]=opt.replace('bus=replacement','bus=copyctl').replace('nsid=2','nsid=1')
                    argv[idx-1:idx-1]=['-device',f'nvme,id=copyctl,serial=PZ43M-DUP,addr=0c,max_ioqpairs={mirror_depth or depth}']
                    break
        return launch(argv,**kw)
    with k.profile_memory(),patch.object(subprocess,'Popen',attach),old.live(m,*args,**kwargs) as x:
        devices=x.g.qmp('query-pci')[0]['devices']
        targets=sorted((v['slot'],v['qdev_id'],v['regions'][0]['address']) for v in devices
                       if v['qdev_id'] in ('replacement','copyctl','dock','primarybay'))
        assert [e[0] for e in targets]==([11,12] if dual and kwargs.get('mirror',True) else [11])
        print('CONTROLLERS',targets,flush=True)
        x.direct=x.key
        def key(name,*a,**kw):
            x.direct(name,*a,**kw)
            settle(x)
        x.key=key
        yield x
def sizes(x):
    return struct.unpack('<QQ',x.g.memory(x.p+U+0xe40,16))
def visible(x,o):
    assert x.g.memory(x.p+j.M,len(o.meta))==o.meta
    assert x.g.memory(x.p+j.ROOT,32)==o.nv
    files=sorted((v[0],name,len(v[3])) for name,v in o.files.items() if not name.startswith(b'@'))
    mode,(gen,idx,_,cap,used,mask,num,size,_),_,_=ui(x)
    assert mode==12 and (gen,cap,used,num)==(o.gen,o.cap,sum(v[2] for v in o.files.values()),len(files))
    assert sizes(x)[0]==(files[idx][2] if files else 0)
    start=max(0,idx-5)
    assert x.g.memory(x.p+U+0xe50,432)==b''.join(struct.pack('<Q64s',sz,name) for _,name,sz in files[start:start+6]).ljust(432,b'\0')
    return idx
def commit(x,o,op,*args,**kw):
    with k.profile_memory(),patch.object(old,'visible',visible):return old.commit(x,o,op,*args,**kw)
@contextmanager
def presented(x,required=0):
    # With concurrent workers the idle poll may last less than one QMP
    # round trip. Freeze at a completed presentation instead. Keep
    # the usual physical VRAM, FIFO, damage and scanout comparisons.
    def freeze_frame():
        for _ in range(100):
            x.g.qmp('stop')
            x.active=False
            if not x.u(lab.STATE) and not x.u(lab.LIVE+24):
                if required:
                    assert x.u(k.LIVECOUNT)==required and x.u(k.READY)==(1<<required)-1
                return
            x.start()
            time.sleep(.005)
        raise AssertionError('no complete frame')
    with patch.object(x,'stop',freeze_frame):yield

def screen(x,name):
    import sys
    x.frame(name)
    if '--record' in sys.argv:
        from PIL import Image
        Image.open(x.g.base/'screen.ppm').save(k.HERE/(name+'.png'))

from oracle43p import Directory
class Audit(Directory):
    def __init__(self,o):
        super().__init__(o.m.pair,o.max,o.nv)
        self.model=o
    def record(self,raw=None,start=None):
        o=self.model
        if raw is not None:o.store(528+8*start,raw)
        o.store(264*((self.gen-1)%2),self.meta)
        o.nv=self.nv
        o.gen=self.gen
        print('COMMIT',self.receipt,flush=True)
    def put(self,*args,**kwargs):
        start=super().put(*args,**kwargs)
        self.record(args[3],start)
        return start
    def disks(self,x):
        o=self.model
        observed=x.g.memory(x.p+j.M,SLOT)
        assert observed==self.meta,[(i,l,r) for i,(l,r) in enumerate(zip(observed,self.meta)) if l!=r][:12]
        assert x.g.memory(x.p+j.ROOT,32)==o.nv
        assert o.a==o.m.disk.read_bytes() and o.b==(o.m.path/'replica.img').read_bytes()
        print('DISKS',self.gen,sha(o.a),sha(o.b),self.nv.hex(),flush=True)

def manual(x):
    st=press(x,'f9','m',mode=12,note=b'Mounted / manual')
    assert x.u(k.MOUNT)==x.u(k.MANUAL)==1
    return st[1]

def joined(x,before=0):
    x.wait(lambda:x.u(k.ATTEMPTS)>before and not x.u(k.AUTOJOB) and
           ui(x)[2].startswith((b'Mirror rebuilt',b'Mirror rejected')),'autonomous rejoin',240)
    status=[x.u(v) for v in (k.ATTEMPTS,k.AUTOOK,k.REJECTED,k.ONLINE,k.MASK,k.LIMIT,k.STEPS,k.REBUILT)]
    print('AUTOMATIC',*status,x.g.memory(x.p+k.ROOT,32).hex(),flush=True)
    return status
