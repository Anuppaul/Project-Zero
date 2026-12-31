"""External QEMU equipment, disposable media and observation tools."""
from pathlib import Path
import sys,subprocess,shutil,os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os37'))
from lab37 import *
from regress import old
import driver38 as driver,lab37,check37,ui38
from board import D,LIMIT,END38,MM
def fixture38():
    return b'PZNV0038'+bytes(504)+bytes(range(256))*32766
def hardware(directory,devices='uans',ro=False):
    args=[]
    if 'u' in devices:
        args+=['-device','piix3-usb-uhci,id=host38']
        if 's' in devices:
            args+=['-device','usb-kbd,id=keys38,bus=host38.0,port=1','-device','usb-mouse,id=mouse38,bus=host38.0,port=2']
    if 'l' in devices:
        args+=['-audiodev','alsa,id=wav38,in.dev=input38,out.dev=zero38,in.mixing-engine=off,in.fixed-settings=off,out.mixing-engine=off,out.fixed-settings=off','-device','AC97,id=audio38,audiodev=wav38']
    if 'a' in devices:
        args+=['-audiodev','wav,id=wav38,path='+str(directory/'out.wav')+',out.frequency=48000,out.channels=2,out.format=s16',
               '-device','AC97,id=audio38,audiodev=wav38']
    if 'n' in devices:
        args+=['-drive','if=none,id=ns38,format=raw,file='+str(directory/'nv.img')+(',readonly=on' if ro else ''),
               '-device','nvme,id=disk38,serial=PZ38-LAB,drive=ns38,max_ioqpairs=4']
    return args
@contextlib.contextmanager
def equipment(directory,devices='uans',ro=False):
    real=subprocess.Popen
    def start(args,**kw):
        if '-machine' in args:
            args=args+hardware(directory,devices,ro)
            if 'l' in devices:
                kw['env']=dict(os.environ,ALSA_CONFIG_PATH=str(directory/'audio.conf'))
        return real(args,**kw)
    with patch.object(subprocess,'Popen',start):yield

# R34 complete supervisor walk extended to a 64-bit MMIO BAR and dedicated PT.
P=4096
qwords=t.qwords
def memory(g,p,n,base,sections,size):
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
    lfb=v.framebuffer(g,p)
    for i in range(300):expected[lfb+i*P]=(lfb+i*P,True,False)
    expected[0xfee00000]=(0xfee00000,True,False)
    physical=b.q(g,p,D+32)
    if physical:
        for offset in (0,P):expected[MM+offset]=(physical+offset,True,False)
    used=set();actual={}
    def walk(addr,level,va):
        assert addr not in used and (p<=addr<p+0x419000 or addr==p+D+0x4000)
        used.add(addr)
        for i,e in enumerate(qwords(g,addr,512)):
            if not e:continue
            vaddr=va+i*(1<<(12+9*(level-1)));child=e&0xffffffffff000
            if level>1:
                assert e&~0xfffff020==3
                walk(child,level-1,vaddr)
            else:
                io=MM<=vaddr<MM+8192 or lfb<=vaddr<lfb+300*P or vaddr==0xfee00000
                assert e&~0x800ffffffffff062==(25 if io else 1),(hex(e),hex(vaddr))
                actual[vaddr]=(child,bool(e&2),not e>>63)
    walk(p+0x123000,4,0)
    assert actual==expected,(list(actual.items()-expected.items())[:5],list(expected.items()-actual.items())[:5])
    assert len(set(z[0] for z in actual.values()))==len(actual) and not any(w and x for _,w,x in actual.values())
    print('PASS supervisor leaves',len(actual),'44 guard gaps, NX, no writable executable aliases')
def input_signal():
    return b''.join(struct.pack('<hh',80*i,-80*i) for i in range(256))*16
def audio_fixture(path):
    (path/'source.raw').write_bytes(input_signal()*512)
    (path/'audio.conf').write_text(f'''</usr/share/alsa/alsa.conf>
pcm.zero38 {{
 type file
 slave.pcm "null"
 file "{path}/render.raw"
 format "raw"
}}
pcm.input38 {{
 type file
 slave.pcm "null"
 file "/dev/null"
 infile "{path}/source.raw"
 format "raw"
}}
''')
@contextlib.contextmanager
def boot38(directory,n,mod,raw,state,devices='uans',ro=False,fault=False):
    if 'l' in devices:audio_fixture(directory)
    with equipment(directory,devices,ro),patch.object(w,'image',driver.image), \
         patch.object(lab37,'END',END38),patch.object(check37,'END',END38), \
         patch.object(z.records,'MAPPED',LIMIT),patch.object(t,'memory',memory), \
         session(n,mod,raw,state,fault) as (g,p,bounds):
        print('R38',devices or 'legacy','fault',fault,'EFI',len(v.c.EFI),t.sha(v.c.EFI),flush=True)
        old.ready(g,p,bounds,lambda:b.q(g,p,STATE+8)>=1 and b.q(g,p,M+72) and b.q(g,p,D+8)>=10 and not b.q(g,p,STATE) and not b.q(g,p,LIVE+24))
        assert g.memory(p+D,8)==b'PZHWR038'
        with ui38.install(w):check37.manager_maps(g,p)
        assert b.q(g,p,D+0x28)&0xffffffff or 'u' not in devices
        if 'n' in devices:
            bars=[x['regions'][0]['address'] for x in g.qmp('query-pci')[0]['devices'] if x['id']['vendor']==0x1b36 and x['id']['device']==16]
            assert bars==[b.q(g,p,D+32)] and bars[0]>2**32
        yield g,p,bounds
        assert g.disk.read_bytes()==raw
