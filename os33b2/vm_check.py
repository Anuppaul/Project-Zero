"""Independent actual QMP/TCG checks; Python only external test tooling."""
import sys,struct,json,time,contextlib,os,importlib.util,hashlib,re
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
from layout import image,package,boot_packages,prev,k
# Independent constants, deliberately not imported from native ABI.
N=4;ROOTS=0x375000;STEP=0x7000;C=0x391000;J=0x392000;S=0x393000;SIZE=0x394000;R=0x374000;A=0x373000;P=4096;CAP=J+0x400;D=J+0x600
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('r33a_test_pool',ROOT/'os33a/vm_check.py')
r=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{'layout':prev.a}):spec.loader.exec_module(r)
v=r.v
def q(g,p,off):return struct.unpack('<Q',g.memory(p+off,8))[0]
def row(g,p,i):return struct.unpack('<16Q',g.memory(p+J+0x100+i*0x80,128))
def cap(g,p,i):return struct.unpack('<8Q',g.memory(p+CAP+i*64,64))
def pool(g,p,i):return struct.unpack('<16Q',g.memory(p+J+0x800+(i-2)*0x80,128))
def life(g,p):return struct.unpack('<11Q',g.memory(p+D,88))
def hb(g,p,i):return q(g,p,ROOTS+i*STEP+4*P+0x40)
def pe():
    raw=v.c.EFI;p=v.c.u32(raw,60);opt=p+24
    assert raw[:2]==b'MZ' and raw[p:p+4]==b'PE\0\0'
    assert struct.unpack_from('<HH',raw,p+4)==(0x8664,4)
    assert struct.unpack_from('<H',raw,opt)[0]==0x20b and v.c.u32(raw,opt+32)==P
    assert struct.unpack_from('<H',raw,opt+68)[0]==10
    sections={}
    for i in range(4):
        name,vs,va,rs,ro,_,_,_,_,f=struct.unpack_from('<8sIIIIIIHHI',raw,opt+240+i*40)
        name=name.rstrip(b'\0').decode()
        assert name not in sections and va%P==0 and ro+rs<=len(raw)
        sections[name]=(vs,va,rs,ro,f)
    assert list(sections)==['.text','.rdata','.data','.reloc']
    assert [sections[k][-1]&0xe0000000 for k in sections]==[0x60000000,0x40000000,0xc0000000,0x40000000]
    assert sections['.data'][0]==SIZE
    return v.c.u32(raw,opt+16),v.c.u32(raw,opt+56),v.c.u32(raw,opt+60),sections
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
            assert 0<=app_delta<4*0x7000 and app_delta%0x7000==0,(hex(r['CR3']),hex(p))
            continue # application cohort checked independently
        assert delta%0x6000==0
        result.append((delta//0x6000,v,e,sw,r))
    return result

def wait(g,p,bounds,pred,timeout=25):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if pred():return
        g.qmp('cont');time.sleep(.12);v.pause_poll(g,p,bounds)
    print('DEBUG pool',life(g,p),[pool(g,p,i) for i in (2,3)],[row(g,p,i)[:13] for i in range(N)],flush=True)
    with patch.object(r.a.sc,'COUNT',4):
        for i,vec,err,sw,x in r.a.sc.trace(g,p):
            if vec==6 or i==1 and vec==128 and x['RAX']!=1:print('DEBUG trace',i,vec,{key:hex(x[key]) for key in ('RIP','RAX','RBX','RCX','RDX','RSI','R8')},flush=True)
    raise AssertionError('runtime timeout')
def empty(g,p,i):
    assert not q(g,p,C+8)&(1<<i) and q(g,p,R+i*256)==0 and cap(g,p,i)[4]==0
    assert g.memory(p+ROOTS+i*STEP,STEP)==bytes(STEP)
def live(g,p,i,pkg):
    h,b,code=r.live(g,p,i,pkg);gen,slot,ident=struct.unpack('<Q8xQQ',b[:32])
    if i>=2:
        assert (gen,slot,ident)==(row(g,p,i)[0],i,struct.unpack_from('<I',pkg,12)[0])
        assert cap(g,p,i)[:5]==(i,i,gen,5,1)
        assert cap(g,p,i)[5]==1
        rights=struct.unpack_from('<I',pkg,16)[0]
        status,grant,length,fileid=struct.unpack('<4Q',g.memory(p+C+64+i*32,32))
        assert (status,grant,length)==(1,rights,struct.unpack_from('<I',pkg,20)[0])
        receipt=struct.unpack('<6QqQ',g.memory(p+S+0x100+i*64,64))
        assert receipt==(3,1,0,int(bool(rights&4)),1+int(not rights&4),0,0 if rights&4 else -13,42 if rights&4 else 0),receipt
    return h,b,code
def run(mod,pa,pb,sa,sb,case='cycle',ram=256,raw=None):
    mode={'fault_a':'fault','fault_b':'fault','fault_both':'fault','quarantine':'quarantine'}.get(case,case)
    efi,_=image(mod,mode) if raw is None else raw
    assert pa not in efi and pb not in efi
    v.c.EFI=efi;v.c.IMG=k.disk(efi);v.c.READY=v.READY
    boot=boot_packages(mode);files=r.a.files(boot,(0,1))
    files += [(r.a.fixture.FILE,1,name,data) for name,data in ((b'appa.pza',pa),(b'appb.pza',pb),(b'appa.sig',sa[:192]),(b'appb.sig',sb[:192]),(b'appt.sig',sa[192:]+sb[192:]))]
    disk=r.a.volume(files);t=time.monotonic()
    with contextlib.closing(v.Guest(ram,False,initial=disk)) as g:
        original=v.c.expected_map
        def mapping(base,sections,p,d):
            result=original(base,sections,p,d);mask=q(g,p,C+8)
            for i in range(N):
                if mask>>i&1:
                    x=p+ROOTS+i*STEP+6*P;result[x]=(x,False,False)
            return result
        with patch.object(v.c,'expected_map',mapping),patch.object(v,'pe',pe),patch.object(v.ipc_check,'trace',legacy_trace):p,base,sections,bounds,*_=v.ready(g)
        assert b'Apps 0/2' in r.a.read_serial(g);r.a.check_screen(g,p,3,0)
        wait(g,p,bounds,lambda:hb(g,p,0)>2)
        first=live(g,p,0,boot[0]);assert q(g,p,S+0x100+56)==10
        assert cap(g,p,4)[:5]==(1,4,1,122,1)
        want={2:pa,3:pb}
        if case=='reverse':want={2:pb,3:pa}
        prior={}
        if case in ('cycle','reverse','close','fault_a','fault_b','fault_both','quarantine','stall','exit'):
            wait(g,p,bounds,lambda:min(hb(g,p,2),hb(g,p,3))>2)
            assert tuple(row(g,p,i)[0] for i in (2,3))==(1,1)
            prior={i:live(g,p,i,pkg) for i,pkg in want.items()}
            print('  concurrent generations 1,1 with private roots and heartbeats',[(i,x[0]) for i,x in prior.items()],flush=True)
        if case in ('cycle','reverse'):
            wait(g,p,bounds,lambda:row(g,p,2)[0]==2 and hb(g,p,2)>4 and hb(g,p,3)>4)
            assert q(g,p,C+8)==15
            assert life(g,p)[:7]==(3,1,7,0,1,0,0),life(g,p)
            assert pool(g,p,2)[2:5]==(2,1,0) and pool(g,p,3)[2:5]==(1,0,0)
            assert row(g,p,2)[5]==1 and row(g,p,3)[5]==0
        elif case=='close':
            wait(g,p,bounds,lambda:row(g,p,2)[5]==1 and hb(g,p,3)>4)
            empty(g,p,2);want={3:pb};assert q(g,p,C+8)==11
        elif case.startswith('fault'):
            wantgens=(1 if case=='fault_b' else 2, 1 if case=='fault_a' else 2)
            wait(g,p,bounds,lambda:tuple(row(g,p,i)[0] for i in (2,3))==wantgens and min(hb(g,p,2),hb(g,p,3))>4)
            assert q(g,p,C+8)==15
            assert row(g,p,2)[5:8]==((0,0,0) if case=='fault_b' else (1,1,6))
            assert row(g,p,3)[5:8]==((0,0,0) if case=='fault_a' else (1,1,6))
            assert pool(g,p,2)[6]==(case!='fault_b') and pool(g,p,3)[6]==(case!='fault_a')
        elif case=='quarantine':
            wait(g,p,bounds,lambda:life(g,p)[6]==2)
            empty(g,p,2);empty(g,p,3);want={};assert q(g,p,C+8)==3
        elif case in ('stall','exit'):
            wait(g,p,bounds,lambda:(life(g,p)[8]==1 if case=='stall' else row(g,p,2)[5]==1) and pool(g,p,2)[0]==0)
            empty(g,p,2);want={3:pb};assert q(g,p,C+8)==11
            assert row(g,p,2)[11]==(4 if case=='stall' else 3)
            assert pool(g,p,2)[6]==0
        elif case=='reject_a':
            wait(g,p,bounds,lambda:hb(g,p,2)>4)
            want={2:pb};empty(g,p,3);assert pool(g,p,2)[4]==1 and pool(g,p,2)[10:13]==(2,1,1)
            assert q(g,p,C+8)==7
        elif case=='reject_b':
            wait(g,p,bounds,lambda:pool(g,p,3)[4]==1 and hb(g,p,2)>4)
            want={2:pa};empty(g,p,3);assert pool(g,p,3)[10:14]==(1,0,1,3)
            assert q(g,p,C+8)==7
        else:
            wait(g,p,bounds,lambda:hb(g,p,1)>4);want={}
            empty(g,p,2);empty(g,p,3);assert pool(g,p,2)==pool(g,p,3)==(0,)*16
        snapshots={i:live(g,p,i,pkg) for i,pkg in want.items()}
        if case in ('cycle','reverse','close','fault_a','stall','exit'):
            assert snapshots[3][0]>prior[3][0] and snapshots[3][1:]==prior[3][1:]
            assert row(g,p,3)[0]==1 and row(g,p,3)[5]==0, 'survivor independently unchanged'
        if case=='fault_b':
            assert snapshots[2][0]>prior[2][0] and snapshots[2][1:]==prior[2][1:]
            assert row(g,p,2)[0]==1 and row(g,p,2)[5]==0
        # TCG actual CPL3 trace: physical roots, exact call identities, actual
        # cross-slot and stale generation denial attested by fixture checks.
        with patch.object(r.a.sc,'COUNT',4):trace=r.a.sc.trace(g,p)
        calls=[(i,x['RAX'],x['RBX'],x['RCX'],x['RDX'],x['RSI'],x['R8']) for i,vec,err,sw,x in trace if vec==128]
        assert any(i==0 and op==0x27 and obj==4 for i,op,gen,obj,epoch,rs,z in calls)
        for i,pkg in want.items():
            own=[(obj,epoch) for j,op,b,obj,epoch,rs,z in calls if j==i and op==0x23]
            if row(g,p,i)[0]==2:assert own==[(i,1),(i^1,1),(i,2),(i^1,2),(i,1)],own
            else:assert own==[(i,1),(i^1,1)],own
        for i in (2,3):
            if case in ('no_launch','reject_a','reject_b') and i not in want:assert not any(j==i for j,*_ in trace)
        faults=[i for i,vec,*_ in trace if i>=2 and vec==6]
        assert sorted(faults)==({'fault_a':[2],'fault_b':[3],'fault_both':[2,3],'quarantine':[2,3],'stall':[2]}.get(case,[])),faults
        if case in ('fault_a','fault_b','fault_both','quarantine'):
            decisions=[(b,rs,z) for i,op,b,obj,epoch,rs,z in calls if i==1 and op==0x25]
            expected=[]
            for i in faults:expected.extend([(i,2,int(case!='quarantine')),(i,1,int(case!='quarantine'))])
            assert decisions==expected,(decisions,expected)
        if case=='exit':assert sum(i==2 and op==2 for i,op,*_ in calls)==1
        if case in ('cycle','reverse'):
            first_id=0x1002 if case=='reverse' else 0x1001
            second_id=0x1001 if case=='reverse' else 0x1002
            assert [(op,b,rs) for i,op,b,obj,epoch,rs,z in calls if i==1 and op==0x28]==[(0x28,2,1),(0x28,2,1)]
            assert [b for i,op,b,obj,epoch,rs,z in calls if i==1 and op==0x27]==[first_id,first_id,second_id,second_id,first_id]
        g.qmp('cont');os.write(g.tx,b'*');assert struct.unpack('<8s3Q',v.c.readn(g.rx,32))[:3]==(b'PZACK002',42,1)
        time.sleep(.1);v.pause_poll(g,p,bounds)
        wait(g,p,bounds,lambda:hb(g,p,0)>first[0] and all(hb(g,p,i)>data[0] for i,data in snapshots.items()))
        after=live(g,p,0,boot[0]);assert after[1:]==first[1:]
        for i,pkg in want.items():assert live(g,p,i,pkg)[1:]==snapshots[i][1:]
        assert g.disk.read_bytes()==disk and q(g,p,A+8)==0
        # Independent final kernel mapping oracle including reclaimed aliases.
        lfb=v.framebuffer(g,p);leaves,_,_=v.walk_page_tables(g,p,p+0x123000,lfb)
        expected=original(base,sections,p,v.c.diagnostic(g,p))
        for off in (0x135000,0x13a000,0x13f000,0x144000,0x149000,0x2dc000,0x35d000):del expected[p+off]
        for off in (0x131000,0x132000):expected[p+off]=(p+off,False,False)
        if lfb:expected.update({lfb+i*P:(lfb+i*P,True,False) for i in range(300)})
        for i in range(N):
            x=p+ROOTS+i*STEP+6*P
            expected[x]=(x,not bool(q(g,p,C+8)&(1<<i)),False)
        assert leaves==expected,'final exact supervisor map / no writable executable alias'
        print(' lifecycle',life(g,p),'pool2',pool(g,p,2),'pool3',pool(g,p,3),flush=True)
        print(f'PASS runtime pool {case} {ram} MiB live={sorted(want)} survivor {first[0]} -> {after[0]} exact paging, native authority and unchanged disk; {time.monotonic()-t:.3f}s',flush=True)
FIXTURES=Path(__file__).with_name('public_fixtures.json')
def fixtures():
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048);mod=key.public_key().public_numbers().n.to_bytes(256,'little')
    out=[]
    for name,ram in [('cycle',256),('reverse',384),('close',256),('fault_a',256),('fault_b',256),('fault_both',256),('quarantine',256),('stall',256),('exit',256),('reject_a',256),('reject_b',256),('no_launch',256)]:
        pa=package(0x1001,2,5,name in ('fault_a','fault_both','quarantine','stall'),name=='exit');pb=package(0x1002,3,1,name in ('fault_b','fault_both','quarantine'))
        sa=key.sign(pa,padding.PKCS1v15(),hashes.SHA256())[::-1];sb=key.sign(pb,padding.PKCS1v15(),hashes.SHA256())[::-1]
        if name=='reject_a':sa=sa[:200]+bytes([sa[200]^1])+sa[201:]
        if name=='reject_b':sb=sb[:30]+bytes([sb[30]^1])+sb[31:]
        out.append(dict(name=name,ram=ram,pa=pa.hex(),pb=pb.hex(),sa=sa.hex(),sb=sb.hex()))
    return dict(modulus=mod.hex(),cases=out)
def suite(case):
    f=json.loads(FIXTURES.read_text());mod=bytes.fromhex(f['modulus'])
    pub=rsa.RSAPublicNumbers(65537,int.from_bytes(mod,'little')).public_key()
    from cryptography.exceptions import InvalidSignature
    for item in f['cases']:
        n=item['name']
        if case not in ('all',n):continue
        pa,pb,sa,sb=(bytes.fromhex(item[x]) for x in ('pa','pb','sa','sb'))
        for p,s,expected in ((pa,sa,n!='reject_a'),(pb,sb,n!='reject_b')):
            ok=True
            try:pub.verify(s[::-1],p,padding.PKCS1v15(),hashes.SHA256())
            except InvalidSignature:ok=False
            assert ok==expected
        run(mod,pa,pb,sa,sb,n,item['ram'])
if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser();cli.add_argument('--case',default='all');cli.add_argument('--make-fixtures',action='store_true');args=cli.parse_args()
    if args.make_fixtures:
        with FIXTURES.open('x') as f:json.dump(fixtures(),f,indent=2);f.write('\n')
    suite(args.case)
