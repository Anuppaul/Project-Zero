"""QEMU TCG hardware profile. Capture the emulated GPU's own register trace."""
import display41 as display
from display41 import gpu,G
import lab40
from lab40 import *
from check40 import Trial
HERE=gpu.HERE
@contextlib.contextmanager
def session41(path,n,mod,raw,state,srv,svga=True):
    image,labels=display.image(mod,srv.config,srv.key)
    print('R41 normalized EFI',len(image),t.sha(net39.template(image,labels,srv.config,srv.key)))
    previous=subprocess.Popen
    def start(args,**kw):
        if '-machine' in args:
            args=args[:]
            if svga:
                args[args.index('VGA,romfile=')]='vmware-svga,romfile='
                args+=['-trace','enable=vmware_*,file='+str(path/'device.log')]
        return previous(args,**kw)
    with display.layer(),patch.object(subprocess,'Popen',start),patch.object(lab40,'memory',memory41), \
         session40(path,n,mod,raw,state,srv) as args:
        assert v.c.EFI==image
        yield args
def memory41(g,p,n,base,sections,size):
    length,key,stride=qwords(g,p+40,3)
    rows=v.c.memory_oracle(g.memory(p+256,length),stride)
    d=v.c.diagnostic(g,p)
    m.allocator(g,p,base,size,rows,d)
    expected=v.c.expected_map(base,sections,p,d)
    for off in (0x135000,0x13a000,0x13f000,0x144000,0x149000,0x2dc000,0x35d000):del expected[p+off]
    for j in range(7):
        bank=p+0x3a5000+j*65536
        for gap in (4,8,10,12,14):del expected[bank+gap*P]
        if j<n-1:
            for x in [P,2*P]:expected[bank+x]=(bank+x,False,False)
    for off in (0x131000,0x132000):expected[p+off]=(p+off,False,False)
    for i in (0,1):
        x=p+0x375000+0x7000*i+6*P
        expected[x]=(x,False,False)
    for j,x in enumerate(m.arena(g,p)):
        if 0<j<511 and x:expected[(1<<32)+P*j]=(x&0xfffff000,bool(x&2),False)
    lfb=b.q(g,p,VIDEO+24)
    for i in range(1200):expected[lfb+i*P]=(lfb+i*P,True,False)
    expected[0xfee00000]=(0xfee00000,True,False)
    physical=b.q(g,p,D+32)
    if physical:
        for offset in (0,P):expected[MM+offset]=(physical+offset,True,False)
    fifo=b.q(g,p,G+16)
    if fifo:
        for j in range(16):expected[gpu.FIFO+j*P]=(fifo+j*P,True,False)
    used=set();actual={}
    def walk(addr,level,va):
        assert addr not in used and (p<=addr<p+0x419000 or addr==p+D+0x4000 or p+G+4096<=addr<p+G+0x5000)
        used.add(addr)
        for i,e in enumerate(qwords(g,addr,512)):
            if not e:continue
            vaddr=va+i*(1<<(12+9*(level-1)));child=e&0xffffffffff000
            if level>1:
                assert e&~0xfffff020==3
                walk(child,level-1,vaddr)
            else:
                io=gpu.FIFO<=vaddr<gpu.FIFO+65536 or MM<=vaddr<MM+8192 or lfb<=vaddr<lfb+1200*P or vaddr==0xfee00000
                assert e&~0x800ffffffffff062==(25 if io else 1),(hex(e),hex(vaddr))
                actual[vaddr]=(child,bool(e&2),not e>>63)
    walk(p+0x123000,4,0)
    assert actual==expected,(list(actual.items()-expected.items())[:5],list(expected.items()-actual.items())[:5])
    assert len(set(z[0] for z in actual.values()))==len(actual) and not any(w and x for _,w,x in actual.values())
    print('PASS supervisor leaves',len(actual),'44 guard gaps, NX, no writable executable aliases')
