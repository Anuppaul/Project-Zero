"""External QMP / TCG oracle for executed native registry operations."""
import tempfile,re
from tpm_lab import attach,nv,sha,genesis
import contextlib,hashlib,importlib.util,json,os,struct,sys,time
from pathlib import Path
from unittest.mock import patch
from layout import image,boot_packages,prev,k,SIZE,CASES
from fixtures import fixtures
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('r33b2_check_catalog',ROOT/'os33b2/vm_check.py')
b=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{'layout':prev}):spec.loader.exec_module(b)
v=b.v
P=4096;S=512;REG=0x3b0000;CAT=REG+P;EXTRA=0x3bd000;VA=0x8000000000
b.N=8;b.C=0x3ad000;b.J=0x3ae000;b.S=0x3af000;b.D=b.J+0x780;b.CAP=b.J+0x500
b.r.a.sc.COUNT=8
def legacy_trace(g,p):
    result=[]
    source=(g.base/'exceptions.log').read_text(errors='replace')
    for b in re.split(r'(?m)(?=^\s*\d+: v=[0-9a-fA-F]{2} e=)',source):
        m=re.match(r'^\s*\d+: v=([0-9a-fA-F]+) e=([0-9a-fA-F]+) i=(\d+) cpl=(\d+) IP=([0-9a-fA-F]+):([0-9a-fA-F]+) pc=([0-9a-fA-F]+) SP=([0-9a-fA-F]+):([0-9a-fA-F]+)',b)
        if not m or int(m[4])!=3:continue
        v,e,sw,cpl,cs,rip,pc,ss,rsp=[int(x,16) for x in m.groups()]
        r={key:int(val,16) for key,val in re.findall(r'\b([A-Z][A-Z0-9]+) *=([0-9A-Fa-f]+)',b)}
        assert cs==0x33 and ss==0x2b and rip==pc==r['RIP'] and rsp==r['RSP']
        assert r['CR0']&8 and not r['CR4']&(1<<16)
        assert r['RFL']&2 and r['RFL']&0x200 and not r['RFL']&0x3000
        assert re.search(r'(?m)^FS =0000 0000000000000000 ',b)
        assert re.search(r'(?m)^GS =0000 0000000000000000 ',b)
        delta=r['CR3']-p-0x150000
        if not 0<=delta<10*0x6000:
            app_delta=r['CR3']-p-0x375000
            assert 0<=app_delta<8*0x7000 and app_delta%0x7000==0,(hex(r['CR3']),hex(p))
            continue # application cohort checked independently
        assert delta%0x6000==0
        result.append((delta//0x6000,v,e,sw,r))
    return result

def medium(mode,ps,raw=None):
    files=b.r.a.files(boot_packages(mode),(0,1));sources=[];lba=3411
    for item in CASES[mode]:
        if not isinstance(item,tuple) or not isinstance(item[1],str) or item[1] not in ps:continue
        name=item[1];blob=ps[name]
        if any(n==name for n,_,_ in sources):continue
        ident=struct.unpack_from('<I',blob,12)[0] if len(blob)==25088 else struct.unpack_from('<Q',blob,8)[0]
        desc=struct.pack('<8s3Q',b'PZSRC005',209 if name=='badbound' else lba,len(blob)//512,ident+(name=='badident'))
        files.append((b.r.a.fixture.FILE,1,name.encode(),desc))
        sources.append((name,lba,blob));lba+=len(blob)//512+7
    z=bytearray(b.r.a.volume(files))
    if raw is not None:z[64*S:3400*S]=raw[64*S:3400*S]
    for _,at,blob in sources:z[at*S:at*S+len(blob)]=blob
    return bytes(z)
def info(g,p):
    return g.memory(p+0x3db200,32).hex(),struct.unpack('<4Q',g.memory(p+REG,32)), struct.unpack('<4Q',g.memory(p+REG+256,32)),struct.unpack('<2Q',g.memory(p+CAT,16)),struct.unpack('<4Q',g.memory(p+CAT+512,32)),[struct.unpack('<8I',g.memory(p+CAT+3072+i*32,32)) for i in range(3)]
def run(mod,ps,raw,mode,want,state,ram=256):
    efi,_=image(mod,mode);v.c.EFI=efi;v.c.IMG=k.disk(efi);v.c.READY=v.READY;t=time.monotonic()
    with attach(state),contextlib.closing(v.Guest(ram,False,initial=raw)) as g:
        original=v.c.expected_map
        def mapping(base,sections,p,d):
            result=original(base,sections,p,d);mask=b.q(g,p,b.C+8)
            for i in range(8):
                if mask>>i&1:
                    aliases=[p+b.ROOTS+i*b.STEP+6*P]
                    if i>=2:aliases.extend([p+EXTRA+(i-2)*5*P+n*P for n in range(4)])
                    for x in aliases:result[x]=(x,False,False)
            return result
        with patch.object(v.c,'expected_map',mapping),patch.object(v,'pe',b.pe),patch.object(b,'SIZE',SIZE),patch.object(v.ipc_check,'trace',legacy_trace):
            p,base,sections,bounds,*_=v.ready(g)
        print('boot',mode,ram,hashlib.sha256(efi).hexdigest(),flush=True)
        try:
            b.wait(g,p,bounds,lambda:b.q(g,p,b.ROOTS+b.STEP+4*P+0x48)==1 and b.hb(g,p,0)>2 and all(b.hb(g,p,i)>3 for i in want),timeout=12)
        finally:print('observed',mode,info(g,p),flush=True)
        b.r.a.check_screen(g,p,3,0)
        b.live(g,p,0,boot_packages(mode)[0])
        disk=g.disk.read_bytes()
        verify(g,p,raw,disk,ps,mode,want,mod)
        print('PASS',mode,want,hashlib.sha256(disk).hexdigest(),f'{time.monotonic()-t:.3f}s',flush=True)
        return disk
def fnv(data):
    x=0xcbf29ce484222325
    for c in data:x=((x^c)*0x100000001b3)&((1<<64)-1)
    return x
def snapshot(raw):
    banks=[]
    for n,lba in enumerate((192,208)):
        pos=lba*S;seal=raw[pos:pos+S]
        if not any(seal):continue
        cat=raw[pos+S:pos+11*S];gen=struct.unpack_from('<Q',cat,8)[0]
        expected=struct.pack('<8sQQ',b'PZSEAL05',gen,fnv(cat))
        assert cat[:8]==b'PZCAT005' and (gen-1)%2==n
        assert seal==expected+struct.pack('<Q',fnv(expected))+bytes(480)
        banks.append((gen,cat))
    return max(banks,default=(0,bytes(5120)))
def expected(raw,ps,transactions,mod):
    z=bytearray(raw);gen,old=snapshot(raw);cat=bytearray(old);pkgs=0
    for name in transactions:
        cat[16:48]=sha(cat[16:48]+sha(cat)) if gen else genesis(mod)
        gen+=1;struct.pack_into('<8sQ',cat,0,b'PZCAT005',gen)
        if name.startswith('keys'):cat[512:3072]=ps[name]
        elif name=='remove':
            row=list(struct.unpack_from('<8I',cat,3072));row[2:5]=[0,0,2];row[6:]=[0,0]
            struct.pack_into('<8I',cat,3072,*row)
        else:
            pkg=ps[name];pkgs+=1
            ident,rights,n,version,key,entry=struct.unpack_from('<6I',pkg,12)
            rows=[struct.unpack_from('<8I',cat,3072+32*i) for i in range(32)]
            idx=next((i for i,r in enumerate(rows) if r[0]==ident),None)
            if idx is None:idx=next(i for i,r in enumerate(rows) if r[0]==0);bank=0
            else:bank=1-rows[idx][5]
            struct.pack_into('<8I',cat,3072+idx*32,ident,version,rights,key,1,bank,n,entry)
            cat[4096+idx*32:4128+idx*32]=sha(pkg)
            at=(256+idx*98+bank*49)*S;z[at:at+len(pkg)]=pkg
        at=(192+(gen-1)%2*16)*S
        seal=struct.pack('<8sQQ',b'PZSEAL05',gen,fnv(cat))
        z[at:at+11*S]=seal+struct.pack('<Q',fnv(seal))+bytes(480)+cat
    return bytes(z),cat,12*len(transactions)+49*pkgs,3*len(transactions)+pkgs
TX={'expand':['scale001','scale002','scale003','scale004'],'advance':['keys0002'],'one':['keys0001'],'discover':['keys0001','incoming'],'capacity':['gamma001'],'install':['keys0001','alpha001','beta0001','gamma001'],'rotate':['keys0002','beta0002'],'revoke':['keys0003'],'replace':['alpha002'],'uninstall':['remove'],'restore':['alpha003']}
def stats(g):
    s={x.get('device'):x['stats'] for x in g.qmp('query-blockstats')}
    if 'work' in s:
        assert s['esp']['wr_bytes']==0;s['ide1-hd0']=s['work']
    else:assert s['ide0-hd0']['wr_bytes']==0
    return tuple(s['ide1-hd0'][n] for n in ('wr_bytes','wr_operations','flush_operations','failed_wr_operations'))
def live(g,p,i,pkg,trace):
    root=p+0x375000+i*0x7000;ext=p+EXTRA+(i-2)*5*P
    m=g.memory(root,7*P);x=g.memory(ext,5*P)
    ident,rights,length,version,key,entry=struct.unpack_from('<6I',pkg,12)
    nx=1<<63
    pt=bytearray(4*P)
    for off,val in [(0,b.q(g,p,0x123000)&~32),(8,root+P|7),(P,root+2*P|7),(2*P,root+3*P|7),
        (0x3008,root+4*P|nx|7),(0x3018,root+5*P|nx|7),(0x3020,root+6*P|5),(0x3028,ext|5),(0x3030,ext+P|5),(0x3038,ext+2*P|5),(0x3040,ext+3*P|nx|5),(0x3048,ext+4*P|nx|7)]:
        struct.pack_into('<Q',pt,off,val)
    real=bytearray(m[:4*P])
    for off in range(0,4*P,8):
        val=struct.unpack_from('<Q',real,off)[0]
        if val:struct.pack_into('<Q',real,off,val&~(0x60 if off>=3*P else 0x20))
    assert real==pt,('page tables',i)
    assert m[6*P:]+x[:3*P]==pkg[256:256+length].ljust(16384,b'\xcc')
    assert x[3*P:4*P]==pkg[16640:20736]
    assert x[4*P:]==struct.pack('<Q',18)+bytes(P-8)
    gen=b.row(g,p,i)[0]
    assert struct.unpack_from('<Q8xQQ',m,4*P)==(gen,i,ident)
    assert b.cap(g,p,i)[:6]==(i,i,gen,5,1,1)
    assert struct.unpack('<4Q',g.memory(p+b.C+64+i*32,32))==(1,rights,length,ident)
    receipt=struct.unpack('<6QqQ',g.memory(p+b.S+256+i*64,64))
    assert receipt==(3,1,0,int(bool(rights&4)),1+int(not rights&4),0,0 if rights&4 else -13,42 if rights&4 else 0),receipt
    calls=[x['RAX'] for j,vec,err,sw,x in trace if j==i and vec==128 and VA+0x7000<=x['RIP']<VA+0x8000]
    first=[45,35,35,32,33,34]
    assert calls[:6]==first,calls[:8]
    if gen==2:assert [n for n in calls if n!=1][-7:]==[45,35,35,35,32,33,34]
def verify(g,p,raw,disk,ps,mode,want,mod):
    assert b.cap(g,p,8)[:5]==(1,8,1,2042,1)
    if mode in ('witness','rollback'):
        result=struct.unpack('<q',g.memory(p+0x375000+0x7000+4*P+0x50,8))[0]
        assert result==(-5 if mode=='rollback' else 2)
        print('Manager launch result',result)
    if mode in ('closed','rollback'):
        assert b.q(g,p,REG+8)==2 and disk==raw;ops=flush=0
    else:
        target,cat,ops,flush=expected(raw,ps,TX.get(mode,[]),mod)
        assert target==disk,(mode,next(i for i,(a,c) in enumerate(zip(target,disk)) if a!=c))
        # A newer disk bank may be durable but not yet extended.
        if mode=='reboot' and g.memory(p+CAT,5120)!=cat:
            pos=(193+(struct.unpack_from('<Q',cat,8)[0]%2)*16)*S
            cat=raw[pos:pos+5120]
        assert g.memory(p+CAT,5120)==cat
        assert g.memory(p+0x3db200,32)==sha(cat[16:48]+sha(cat))
        assert b.q(g,p,REG+8)==1
    assert stats(g)==(ops*S,ops,flush,0),stats(g)
    with patch.object(b.r.a.sc,'COUNT',8):trace=b.r.a.sc.trace(g,p)
    assert not any(vec in (6,13,14) for i,vec,*_ in trace)
    ops_seen=[(x['RAX'],x['RBX']) for i,vec,err,sw,x in trace if i==1 and vec==128 and x['RAX']!=1]
    requests=[(n,int.from_bytes(arg.encode(),'little') if isinstance(arg,str) else arg) for item in CASES[mode] if item!='wait' for n,arg,_ in [(40,2,0) if item=='close' else item]]
    if mode in ('full','reuse','shrink'):
        requests=[(39,i) for i in range(0x4ffe,0x5005)]
        if mode=='reuse':requests+=[(40,4),(39,0x5004),(40,4)]
        if mode=='shrink':requests+=[(40,i) for i in range(7,1,-1)]
        assert b.q(g,p,b.J+48)==8 and b.life(g,p)[4]==1
        assert all(any(k==i and vec==128 and x['RAX']==1 for k,vec,_,_,x in trace) for i in range(2,8))
        if mode=='reuse':assert b.row(g,p,4)[0]==2
    if mode=='discover':requests[-1]=(39,struct.unpack_from('<I',ps['incoming'],12)[0])
    assert ops_seen==requests,(ops_seen,requests)
    assert b.q(g,p,b.J+40)==max([1]+list(want))+1
    assert b.q(g,p,b.C+8)==3+sum(1<<i for i in want)
    assert not any(g.memory(p+0x3dc000,P))
    for i in range(2,8):
        if i in want:live(g,p,i,ps[want[i]],trace)
        else:
            b.empty(g,p,i);assert not any(g.memory(p+EXTRA+(i-2)*5*P,5*P))
    if mode in ('uninstall','revoke'):
        assert b.row(g,p,2)[5]==1 and b.row(g,p,3)[5]==0
        assert any(i==2 and vec==128 and x['RAX']==1 for i,vec,err,sw,x in trace)
        if mode=='revoke':
            cut=next(j for j,(i,vec,err,sw,x) in enumerate(trace) if i==1 and vec==128 and x['RAX']==45)
            assert not any(i==2 for i,*_ in trace[cut+1:])
    if mode=='corrupt':
        assert b.pool(g,p,2)[4]==1 and b.pool(g,p,2)[2]==1
        first_launch=[j for j,(i,vec,err,sw,x) in enumerate(trace) if i==1 and vec==128 and x['RAX']==39]
        assert not any(i==2 for i,*_ in trace[:first_launch[1]])
    print('QMP bytes/ops/flush/errors',stats(g),'exact disk, catalog health, slot isolation and CPL3 trace',flush=True)
def suite():
    mod,ps=fixtures()
    two={2:'alpha001',3:'beta0001'}
    six={**two,4:'gamma001',5:'scale001',6:'scale002',7:'scale003'}
    with tempfile.TemporaryDirectory() as state:
        assert nv(state,mod)==genesis(mod)
        raw=None
        for mode,want in [('install',two),('expand',{}),('full',six),('reuse',{**six,4:'scale004'}),('shrink',{})]:
            raw=run(mod,ps,medium(mode,ps,raw),mode,want,state)
            gen,cat=snapshot(raw)
            digest=nv(state);assert digest==sha(cat[16:48]+sha(cat))
            print('TPM permanent state verified',gen,digest.hex(),flush=True)
if __name__=='__main__':suite()
