"""R34 actual VM qualification. QMP reads memory only. No injected guest code."""
from pathlib import Path
from runtime import image,END as EXTENT
from native import f
from unittest.mock import patch
import sys
if not __debug__:raise RuntimeError("Assertions must be enabled")
import struct
HERE=Path(__file__).resolve().parent
from registry_abi import MEM
sys.path.insert(0,str(HERE.parent/"os33f"))
import importlib.util
spec=importlib.util.spec_from_file_location("g_vm",HERE.parent/"os33f/vm_check.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
import subprocess,contextlib,time,tempfile
def guest(n):
    real=subprocess.Popen
    def start(args,**kw):
        if '-machine' in args:
            args=args+['-smp',str(n)]
        return real(args,**kw)
    return patch.object(subprocess,'Popen',start)
def reg(g,i):
    return g.qmp('human-monitor-command',**{'command-line':'info registers','cpu-index':i})
import re,hashlib
v,b=m.v,m.b
P=4096
def sha(z):return hashlib.sha256(z).hexdigest()
def qwords(g,p,k):return struct.unpack('<%dQ'%k,g.memory(p,k*8))
def processors(g,p,n,want,mode,labels,base):
    info=g.qmp('query-cpus-fast')
    assert len(info)==n and len({c['thread-id'] for c in info})==n
    meta=qwords(g,p+0x3a2000,26)
    assert meta[:2]==(n,n) and meta[12]==n and meta[15]==1 and meta[16]==meta[17] and meta[23]==0
    assert 1<=meta[24]<=n
    if n>1:
        assert 4096<=meta[2]<0xa0000 and not any(g.memory(meta[2],P))
        assert not any(g.memory(p+0x3a4000,P)) and meta[13]%2==1
    loads=[2]+[0]*(n-1)
    owners=[0,0]+[255]*14
    for slot in sorted(want):
        cpu=loads.index(min(loads));owners[slot]=cpu;loads[cpu]+=1
    assert g.memory(p+0x418020,8)==bytes(loads).ljust(8,b'\0')
    assert qwords(g,p+0x418000,1)[0]==sum(1<<i for i in [0,1,*want])
    assert g.memory(p+0x3a20a0,16)==bytes(owners)
    seen=0;cs=[]
    for i in range(n):
        r=reg(g,i)
        data={k:int(x,16) for k,x in re.findall(r'\b([A-Z][A-Z0-9]+) *=([0-9A-Fa-f]+)',r)}
        assert data['CPL']==0 and data['CR3']==p+0x123000 and data['TR']==24
        assert data['CR0']&0xe0010009==0x80010001 and not data['CR4']&0x31080
        assert data['EFER']&0xd00==0xd00
        bank=p+(0x3a5000+(i-1)*65536 if i else 0x373000)
        c=qwords(g,bank,32);cs.append(c)
        assert c[0]==int.from_bytes(b'PZAPSC01','little') and c[1]==0 and c[21]==i and c[19]==int(mode=='watchdog' and i==1)
        assert c[27]<65536 and data['CR4']&0x40600==0x600
        seen|=c[27]
        if i:assert not c[27]&3
        # A watchdog timeout is both a timer preemption and a terminal fault.
        assert c[3]==c[4]+c[5]+c[7]-c[19]
        if not i:continue
        assert c[28]==1 and c[23]==c[25]==meta[13] and c[22]==bank+0x8000
        if want:assert c[24]>=len(want)
        assert bank+0xf000<data['RSP']<=bank+65536
        for key,off,limit in [('GDT',4096,55),('IDT',8192,4095)]:
            z=re.search('(?m)^'+key+r'=\s*([a-f0-9]+)\s+([a-f0-9]+)',r)
            assert (int(z[1],16),int(z[2],16))==(bank+off,limit)
        tss=g.memory(bank+0x3000,104)
        assert [struct.unpack_from('<Q',tss,o)[0] for o in (4,36,44,52)]==[bank+x for x in (0x8000,0xa000,0xc000,0xe000)]
        assert tss[-2:]==b'\x68\0'
        idt=g.memory(bank+0x2000,P);boot=g.memory(p+0x132000,P)
        for vec in range(256):
            target,ist,attr=v.gate_target(idt,vec)
            alt={2:'mp_nmi',64:'mp_wake',65:'mp_timer',255:'mp_spurious'}.get(vec)
            if alt:assert (target,ist,attr)==(base+labels[alt],3 if vec==2 else 0,0x8e)
            else:assert v.gate_target(boot,vec)==(target,ist,attr)
    assert all(seen>>i&1 for i in [0,1,*want])
    if mode in ('full','reuse','shrink'):assert seen==65535
    assert sum(c[7] for c in cs)==int(mode in ('fault','watchdog'))
    print('CPU switches/preemptions/heap requests/remote root checks/slot mask',[(c[3],c[4],c[26],c[24],hex(c[27])) for c in cs])
    print('Epoch, tickets, queued tickets, peak simultaneous dispatch',meta[13],meta[16],meta[18],meta[24])
    ctrl=p+0x418000
    mask,plans,moves,cleared=qwords(g,ctrl,4)
    assert sum(qwords(g,ctrl+128,16))==moves
    visits=qwords(g,ctrl+256,16)
    saves=qwords(g,ctrl+384,16)
    assert saves==qwords(g,ctrl+512,16)
    fx=g.memory(p+0x415000,8192)
    for slot in range(16):
        bank=fx[512*slot:512*(slot+1)]
        if slot in [0,1,*want]:
            assert visits[slot]>>owners[slot]&1 and saves[slot]>0
            assert saves[slot]==b.q(g,p,0x374000+256*slot+16)
            assert all(cs[c][27]>>slot&1 for c in range(n) if visits[slot]>>c&1)
        else:
            assert not any(bank) and visits[slot]==saves[slot]==0
    print('CPU loads, placements, transfers, cleared contexts, FX saves',loads,plans,moves,cleared,sum(saves))
    return cs,meta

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
    used=set();actual={}
    def walk(addr,level,va):
        assert addr not in used and p<=addr<p+0x419000
        used.add(addr)
        for i,e in enumerate(qwords(g,addr,512)):
            if not e:continue
            vaddr=va+i*(1<<(12+9*(level-1)));child=e&0xfffff000
            if level>1:
                assert e&~0xfffff020==3
                walk(child,level-1,vaddr)
            else:
                io=lfb<=vaddr<lfb+300*P or vaddr==0xfee00000
                assert e&~0x80000000fffff062==(25 if io else 1),(hex(e),hex(vaddr))
                actual[vaddr]=(child,bool(e&2),not e>>63)
    walk(p+0x123000,4,0)
    assert actual==expected,(list(actual.items()-expected.items())[:5],list(expected.items()-actual.items())[:5])
    assert len(set(z[0] for z in actual.values()))==len(actual) and not any(w and x for _,w,x in actual.values())
    print('PASS supervisor leaves',len(actual),'44 guard gaps, NX, no writable executable aliases')
def live(g,p,i,pkg):
    ident,rights,length,version,key,entry=struct.unpack_from('<6I',pkg,12)
    count=(length+P-1)//P
    leaves=m.arena(g,p)[i*32:i*32+31]
    assert {n for n,x in enumerate(leaves) if x}==set(range(8+count))|{24,25}
    pa=[x&0xfffff000 for x in leaves]
    root=pa[0]
    assert b.q(g,p,0x374000+i*256+8)==root==b.row(g,p,i)[13]
    def page(n):return g.memory(pa[n],P)
    nx=1<<63
    pt=bytearray(4*P)
    for off,val in [(0,b.q(g,p,0x123000)&~32),(8,pa[1]|7),(P,pa[2]|7),(2*P,pa[3]|7),
        (0x3008,pa[4]|nx|7),(0x3018,pa[5]|nx|7),(0x30a0,pa[6]|nx|5),(0x30a8,pa[7]|nx|7),
        (0x30c0,pa[24]|nx|7),(0x30c8,pa[25]|nx|7)]:
        struct.pack_into('<Q',pt,off,val)
    for n in range(count):struct.pack_into('<Q',pt,0x3020+8*n,pa[8+n]|5)
    real=bytearray(b''.join(page(n) for n in range(4)))
    for off in range(0,4*P,8):
        val=struct.unpack_from('<Q',real,off)[0]
        if val:struct.pack_into('<Q',real,off,val&~(0x60 if off>=3*P else 0x20))
    assert real==pt,('page tables',i)
    assert b''.join(page(8+n) for n in range(count))==pkg[256:256+length].ljust(count*P,bytes([204]))
    assert page(6)==pkg[65792:69888] and page(7)==struct.pack('<Q',18)+bytes(P-8)
    assert page(24)==struct.pack('<I',0x11223344)+bytes(P-4)
    assert page(25)==struct.pack('<I',ident)+bytes(P-4)
    gen=b.row(g,p,i)[0]
    assert struct.unpack_from('<Q8xQQ',page(4))==(gen,i,ident)
    assert b.cap(g,p,i)[:6]==(i,i,gen,2053,1,1)
    assert struct.unpack('<4Q',g.memory(p+b.C+64+i*32,32))==(1,rights,length,ident)
    receipt=struct.unpack('<6QqQ',g.memory(p+b.S+256+i*64,64))
    assert receipt==(3,1,0,int(bool(rights&4)),1+int(not rights&4),0,0 if rights&4 else -13,42 if rights&4 else 0),receipt
    record=qwords(g,p+0x374000+i*256,32)
    assert record[0]==1 and record[2]==record[3]+record[4] and record[5]>=3
    assert record[26]==51 and record[29]==43 and record[27]&0x3202==0x202

def run(n,mod,ps,raw,mode,want,state,override=None,stress=False):
    efi,labels=override or image(mod,mode)
    v.c.EFI=efi;v.c.IMG=f.k.disk(efi);v.c.READY=v.READY
    print('boot',mode,n,sha(efi),flush=True)
    t=time.monotonic()
    with m.attach(state),guest(n),contextlib.closing(v.Guest(256,False,initial=raw)) as g:
        magic,p,_,entry=struct.unpack('<8sQQQ',g.wait())
        assert magic==b'PZLIVE02'
        with patch.object(b,'SIZE',EXTENT):er,size,hs,sections=b.pe()
        base=entry-er
        assert p==base+sections['.data'][1]
        bounds=v.c.poll_bounds(base,sections)
        def complete():
            if b.q(g,p,0x380000+72)!=1 or b.hb(g,p,0)<4:return False
            if mode in ('fault','watchdog') and b.q(g,p,b.D+64)!=1:return False
            if mode in ('revoke','watchdog') and b.q(g,p,0x418100+3*8)!=6:return False
            return all(m.hb(g,p,i)>=5 for i in want)
        end=t+100
        while True:
            # Poll completion first. Repeated stop/resume while the manager
            # is doing PIO can exhaust a sample budget before the next idle.
            time.sleep(.08)
            if not complete() and time.monotonic()<end:continue
            g.qmp('stop')
            regs=g.regs()
            if regs['RSP']==p+0x22000 and bounds[0]<=regs['RIP']<bounds[1] and complete():break
            if time.monotonic()>end:
                print('timeout',qwords(g,p+0x3a2000,25),[b.row(g,p,i)[:9] for i in range(10)])
                raise RuntimeError(mode)
            g.qmp('cont')
        for name in ('.text','.rdata'):
            vs,va,rs,ro,_=sections[name]
            assert g.memory(base+va,min(vs,rs))==efi[ro:ro+min(vs,rs)]
        memory(g,p,n,base,sections,size)
        cs,meta=processors(g,p,n,want,mode,labels,base)
        disk=g.disk.read_bytes()
        expected,cat,ops,flush=m.expected(raw,ps,m.TX.get(mode,[]),mod)
        assert disk==expected and g.memory(p+0x388000,5120)==cat and m.stats(g)==(ops*512,ops,flush,0)
        assert b.q(g,p,b.C+8)==3+sum(1<<i for i in want)
        assert b.q(g,p,b.J+40)==max([1]+list(want))+1
        for i in range(2,16):
            if i in want:live(g,p,i,ps[want[i]])
            else:
                assert not any(m.arena(g,p)[32*i:32*i+31])
                assert b.q(g,p,0x374000+256*i)==0 and b.cap(g,p,i)[4]==0
        if mode=='revoke':
            assert b.row(g,p,2)[5]==1 and b.row(g,p,3)[5]==0
            assert cs[1][27]==12 and cs[2][27]==8 and cs[1][3]>0 and cs[2][3]>0
            print('PASS live revocation on AP1, migrated survivor heartbeat',m.hb(g,p,3))
        if mode=='fault':assert b.row(g,p,3)[6:9]==(1,14,4)
        if mode=='watchdog':
            assert b.row(g,p,2)[6:9]==(1,256,0) and cs[1][4]>=32 and cs[1][3]>32 and cs[1][27]==12 and cs[2][27]==8
            print('PASS isolated AP budget stop after 32 preemptions, survivor heartbeat',m.hb(g,p,3))
        if mode=='pressure':assert b.q(g,p,MEM+32)==1 and b.q(g,p,MEM)==26
        if mode in ('full','reuse','shrink'):
            assert b.q(g,p,b.J+48)==16 and b.life(g,p)[4]==1
            if mode=='reuse':assert b.row(g,p,4)[0]==2
            if mode=='shrink':assert qwords(g,p+MEM,3)==(0,437,437)
        if stress:stress(g,p,cs,meta,n)
    gen,cat=m.snapshot(disk)
    assert m.nv(state)==m.sha(cat[16:48]+m.sha(cat))
    print('PASS',mode,n,gen,sha(disk),f'{time.monotonic()-t:.3f}s',flush=True)
    return disk
two={2:'alpha001',3:'beta0001'}
full={**two,4:'gamma001',**{i+4:f'scale{i:03d}' for i in range(1,12)}}
def suite(n,short=False):
    mod,ps=m.fixtures()
    steps=[('install',two),('pressure',{2:'alpha001'}),('expand',{}),('more',{}),('last',{}),('full',full),('reuse',{**full,4:'scale012'}),('shrink',{}),('fault',{2:'alpha001'})]
    with tempfile.TemporaryDirectory() as state:
        assert m.nv(state,mod)==m.genesis(mod)
        raw=None
        for mode,want in steps[:1] if short else steps:
            raw=run(n,mod,ps,m.medium(mode,ps,raw),mode,want,state)
if __name__=='__main__':suite(int(sys.argv[1]),'--short' in sys.argv)
