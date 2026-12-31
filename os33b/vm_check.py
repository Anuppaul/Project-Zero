"""Independent VM evidence for native signed deferred-slot package admission."""
from pathlib import Path
import sys,struct,contextlib,time,os,hashlib,importlib.util,json
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
from layout import image,package,a,k
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('r33a_vm_check',ROOT/'os33a/vm_check.py')
r=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{"layout":a}):spec.loader.exec_module(r)
v=r.v
def signed(key,pkg):return key.sign(pkg,padding.PKCS1v15(),hashes.SHA256())[::-1]
def run(modulus,pkg,sig,case='valid',ram=256,raw=None):
    good=case in ('valid','valid-b','valid-alt','fault')
    mode='no_launch' if case=='no-launch' else 'fault' if case=='fault' else 'cycle' if good else 'reject'
    efi,_=image(modulus,mode) if raw is None else raw
    assert pkg not in efi,'runtime package must not be embedded in resident'
    v.c.EFI=efi;v.c.IMG=k.disk(efi);v.c.READY=v.READY
    boot=a.packages(mode)[:2];files=r.a.files(boot+[pkg])
    if case!='missing-signature':files.append((r.a.fixture.FILE,1,b'app2.sg0',sig[:128]))
    files.append((r.a.fixture.FILE,1,b'app2.sg1',sig[128:]))
    disk=r.a.volume(files);t=time.monotonic()
    with contextlib.closing(v.Guest(ram,False,initial=disk)) as g:
        original=v.c.expected_map
        def mapping(base,sections,p,d):
            result=original(base,sections,p,d);mask=r.q(g,p+r.C+8)
            for i in range(3):
                if mask>>i&1:
                    x=p+r.ROOTS+i*r.STEP+6*r.P;result[x]=(x,False,False)
            return result
        with patch.object(v.c,'expected_map',mapping):p,base,sections,bounds,*_=v.ready(g)
        assert b'Apps 0/2' in r.a.read_serial(g);r.a.check_screen(g,p,3,0)
        r.wait(g,p,bounds,lambda:r.q(g,p+r.ROOTS+4*r.P+0x40)>2)
        first=r.live(g,p,0,boot[0]);assert r.row(g,p,0)[3]==1 and r.q(g,p+0x38c100+56)==10
        if good:
            try:
                r.wait(g,p,bounds,lambda:r.row(g,p,2)[0]==2 and r.q(g,p+r.ROOTS+2*r.STEP+4*r.P+0x40)>3)
            except AssertionError:
                for i,vec,err,sw,x in r.a.sc.trace(g,p):
                    if i==2:print('DEBUG',vec, {k:hex(x[k]) for k in ('RIP','RAX','RBX','RCX','RDX')},flush=True)
                raise
            assert r.life(g,p)[:6]==((0,1,0,1,1,0) if case=='fault' else (0,2,1,2,2,0)),r.life(g,p)
            assert r.cap(g,p,2)[:5]==(2,2,2,5,1)
            assert r.q(g,p+r.C+8)==7
            r.live(g,p,2,pkg)
            ident,rights,version=struct.unpack_from('<I I 4x I',pkg,12)
            audit=struct.unpack('<7Q',g.memory(p+0x38b700,56))
            assert audit==(2,2,0,0,ident,version,rights),audit
            assert struct.unpack('<4Q',g.memory(p+r.C+128,32))[:3]==(1,rights,struct.unpack_from('<I',pkg,20)[0])
            receipt=struct.unpack('<6QqQ',g.memory(p+0x38c180,64))
            assert receipt==(3,1,0,int(bool(rights&4)),1+int(not rights&4),0,0 if rights&4 else -13,42 if rights&4 else 0),receipt
        elif case=='no-launch':
            r.wait(g,p,bounds,lambda:r.q(g,p+r.ROOTS+r.STEP+4*r.P+0x40)>3)
            r.empty(g,p);assert r.row(g,p,2)[0]==0 and r.cap(g,p,2)==(0,)*8
            audit=struct.unpack('<7Q',g.memory(p+0x38b700,56));assert audit==(0,)*7
        else:
            r.wait(g,p,bounds,lambda:r.q(g,p+r.ROOTS+r.STEP+4*r.P+0x48)==3)
            r.empty(g,p);assert r.life(g,p)[:7]==(0,2,0,1,0,2,3),r.life(g,p)
            assert r.row(g,p,2)[0]==0 and r.cap(g,p,2)==(0,)*8
            audit=struct.unpack('<7Q',g.memory(p+0x38b700,56))
            stage=2 if case in ('missing-signature','short-signature') else 1 if case in ('version','version-b','identity','rights','padding') else 3
            assert audit==(2,0,2,stage,0,0,0),audit
        trace=r.a.sc.trace(g,p)
        calls=[(i,x['RAX'],x['RBX'],x['RCX'],x['RDX']) for i,vec,err,sw,x in trace if vec==128]
        assert any(i==0 and op==0x27 and obj==3 for i,op,gen,obj,epoch in calls)
        if good:
            assert [(op,gen) for i,op,gen,obj,epoch in calls if i==1 and op in (0x27,0x28)]==([(0x27,0)] if case=='fault' else [(0x27,0),(0x28,1),(0x27,1),(0x28,1)])
            if case=='fault':
                assert sum(i==2 and vec==6 for i,vec,err,sw,x in trace)==1
                assert any(i==1 and op==0x25 for i,op,gen,obj,epoch in calls)
            assert [epoch for i,op,gen,obj,epoch in calls if i==2 and op==0x23]==[1,2]
            assert [op for i,op,gen,obj,epoch in calls if i==2 and op in (0x20,0x21,0x22)]==[0x20,0x21,0x22]*2
            if case!='fault':assert not any(i==2 and vec==6 for i,vec,err,sw,x in trace)
        else:assert not any(i==2 for i,*_ in trace)
        g.qmp('cont')
        os.write(g.tx,b'*');assert struct.unpack('<8s3Q',v.c.readn(g.rx,32))[:3]==(b'PZACK002',42,1)
        time.sleep(.2);v.pause_poll(g,p,bounds)
        after=r.live(g,p,0,boot[0]);assert after[0]>first[0] and after[1:]==first[1:]
        assert g.disk.read_bytes()==disk and r.q(g,p+r.A+8)==0
        print(f'PASS signed admission {case} {ram} MiB audit={audit}; survivor {first[0]} -> {after[0]}; disk unchanged; {time.monotonic()-t:.3f}s',flush=True)
FIXTURES=Path(__file__).with_name('public_fixtures.json')
def make_fixtures():
    # Disposable keys live in process memory only; save public modulus and
    # signatures, not private material. No production signing keys involved.
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    mod=key.public_key().public_numbers().n.to_bytes(256,'little')
    good=package();alt=package(version=3,variant=1);other=package(0x1002,3,1,2)
    cases=[]
    for name,p,signpkg,ram in [('valid',good,good,256),('valid-alt',alt,alt,384),('valid-b',other,other,256),('fault',package(fault=True),package(fault=True),256),('tampered',good[:32]+bytes([good[32]^1])+good[33:],good,256),('bad-signature',good,good,256),('missing-signature',good,good,256),('short-signature',good,good,256),('foreign-signature',good,good,256),('version',package(version=1),package(version=1),256),('version-b',package(0x1002,2,1),package(0x1002,2,1),256),('identity',package(0x1003),package(0x1003),256),('rights',package(rights=7),package(rights=7),256),('padding',good[:-1]+b'\1',good[:-1]+b'\1',256)]:
        sig=signed(key,signpkg)
        if name=='bad-signature':sig=sig[:50]+bytes([sig[50]^1])+sig[51:]
        if name=='short-signature':sig=sig[:-1]
        if name=='foreign-signature':sig=signed(rsa.generate_private_key(public_exponent=65537,key_size=2048),p)
        cases.append(dict(name=name,package=p.hex(),signature=sig.hex(),ram=ram))
    return dict(modulus=mod.hex(),cases=cases)
def suite(case='all'):
    data=json.loads(FIXTURES.read_text());mod=bytes.fromhex(data['modulus'])
    public=rsa.RSAPublicNumbers(65537,int.from_bytes(mod,'little')).public_key()
    from cryptography.exceptions import InvalidSignature
    rows=data['cases']+[dict(data['cases'][0],name='no-launch')]
    for row in rows:
        name=row['name'];p=bytes.fromhex(row['package']);sig=bytes.fromhex(row['signature'])
        if case not in ('all',name):continue
        verified=True
        try:public.verify(sig[::-1],p,padding.PKCS1v15(),hashes.SHA256())
        except InvalidSignature:verified=False
        assert verified==(name not in ('tampered','bad-signature','short-signature','foreign-signature')),name
        run(mod,p,sig,name,row['ram'])
if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser();cli.add_argument('--case',default='all');cli.add_argument('--make-fixtures',action='store_true');args=cli.parse_args()
    if args.make_fixtures:
        with FIXTURES.open('x') as f:json.dump(make_fixtures(),f,indent=2);f.write('\n')
    suite(args.case)
