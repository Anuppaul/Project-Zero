"""External Q35 lab. Provision using the previous signed guest then cold boot."""
import native43j as j
from lab43i import *
from audit43i import Model
from registry_abi import private
U=private(1)
@contextlib.contextmanager
def fixture(path,n=196613):
    eui=0x5254000000000000|int.from_bytes(os.urandom(5),'big')
    # R43-I's external issuer generates its namespace identity before signing.
    # Capture that one value rather than overriding the random source.
    init=lab.init
    def start(*args,**kwargs):
        with j.resident(n,eui):return init(*args,**kwargs)
    import lab43i as issuer
    class Ident:
        def __init__(self):self.first=True
        def urandom(self,k):
            assert k==5 and self.first
            self.first=False
            return (eui&((1<<40)-1)).to_bytes(5,'big')
    with patch.object(issuer,'os',Ident()),patch.object(lab,'init',start),issuer.fixture(path,n) as m:
        assert m.eui==eui
        yield m

@contextlib.contextmanager
def live(m,mirror=True,other=None):
    extra=()
    if mirror:
        ident=m.eui^1 if other is None else other
        extra=('-drive',f'format=raw,if=none,id=replica,werror=report,rerror=report,file={m.path}/replica.img',
               '-device',f'nvme-ns,bus=replacement,drive=replica,nsid=2,eui64={ident}')
    real=subprocess.Popen
    def arrange(argv,**kw):
        if '-machine' in argv and mirror:
            argv=list(argv)
            k=argv.index(extra[-1])
            argv.extend(argv[k-1:k+1]);del argv[k-1:k+1]
        return real(argv,**kw)
    with patch.object(subprocess,'Popen',arrange),hardware(m.eui),lab.vm(m.path,1,m.raw,secure=True,mirror=False,extra=extra) as g:
        x=lab.Build(g,*lab.boot(g,m.path,0),m.ps,m.srv)
        assert b'PZ43:SECURE' in lab.serial(m.path)
        print('ORDINARY',int(mirror),int(other is not None),flush=True)
        lab.private(x)
        assert x.frame()==m.frame
        try:yield x
        finally:
            if g.proc.poll() is None:x.stop()
def ui(x):
    b=x.g.memory(x.p+U,4096)
    return (struct.unpack_from('<I',b,128)[0],struct.unpack_from('<Q8I',b,0xe20),
            b[768:800].rstrip(b'\0'),b[256:256+struct.unpack_from('<I',b,144)[0]])
def press(x,*keys,mode=None,note=None):
    for k in keys:x.key(k)
    state=ui(x)
    print('FILES',','.join(keys),*state[:3],state[3][:28],flush=True)
    if mode is not None:assert state[0]==mode,state
    if note is not None:assert state[2].startswith(note),state
    return state
def mount(x):
    st=press(x,'f9','v',mode=12,note=b'Mounted')
    assert x.u(j.MOUNT)==1
    return st[1]
def visible(x,o):
    seen=x.g.memory(x.p+j.M,len(o.meta))
    assert seen==o.meta,[(i,a,b) for i,(a,b) in enumerate(zip(seen,o.meta)) if a!=b][:40]
    assert x.g.memory(x.p+j.ROOT,32)==o.nv
    files=sorted((v[0],k,len(v[3])) for k,v in o.files.items() if not k.startswith(b'@'))
    mode,(gen,idx,_,cap,used,mask,num,size,_),_,_=ui(x)
    assert mode==12 and (gen,cap,used,num)==(o.gen,o.cap,sum(v[2] for v in o.files.values()),len(files))
    assert size==(files[idx][2] if files else 0)
    rows=x.g.memory(x.p+U+0xe60,408)
    start=max(0,idx-5)
    assert rows==b''.join(struct.pack('<I64s',sz,k) for _,k,sz in files[start:start+6]).ljust(408,b'\x00')
    return idx
def commit(x,o,op,*args,**kw):
    t=time.monotonic()
    press(x,'ret',mode=12)
    elapsed=time.monotonic()-t
    o.change(op,*args,**kw)
    idx=visible(x,o)
    assert o.m.disk.read_bytes()==o.a and (o.m.path/'replica.img').read_bytes()==o.b
    print('DISKS',o.gen,sha(o.a),sha(o.b),o.nv.hex(),flush=True)
    print('LIVE',op,o.gen,o.nv.hex(),round(elapsed,4),flush=True)
    return idx
