"""External fixture generation and independent VM oracle. No runtime emulation."""
import contextlib,hashlib,importlib.util,json,os,struct,sys,time
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
from layout import image,body,boot_packages,prev,k,SIZE
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('r33b2_check_registry',ROOT/'os33b2/vm_check.py')
b=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{'layout':prev}):spec.loader.exec_module(b)
v=b.v
P=4096;S=512;REG=0x394000
FIX=Path(__file__).with_name('public_fixtures.json')
def create():
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    data={'modulus':key.public_key().public_numbers().n.to_bytes(256,'little').hex(),'packages':{}}
    for n,i,ver,rights,length in [('a2',4097,2,5,4096),('a3',4097,3,1,4096),('a4',4097,4,5,4096),('b3',4098,3,1,3584),('badrights',4097,4,7,4096)]:
        msg=body(i,ver,rights,length)
        sig=key.sign(msg,padding.PKCS1v15(),hashes.SHA256())[::-1]
        data['packages'][n]=[i,ver,rights,length,sig.hex()]
    FIX.write_text(json.dumps(data,indent=2)+'\n')
def fixtures():
    data=json.loads(FIX.read_text());mod=bytes.fromhex(data['modulus'])
    pub=rsa.RSAPublicNumbers(65537,int.from_bytes(mod,'little')).public_key()
    ps={}
    for n,(i,ver,rights,length,sig) in data['packages'].items():
        msg=body(i,ver,rights,length);sig=bytes.fromhex(sig)
        pub.verify(sig[::-1],msg,padding.PKCS1v15(),hashes.SHA256())
        ps[n]=msg+sig+bytes(224)
    p=bytearray(ps['a4']);p[4150]^=1;ps['invalid']=bytes(p)
    return mod,ps
def fnv(raw):
    h=14695981039346656037
    for x in raw:h=((h^x)*1099511628211)&((1<<64)-1)
    return h
def seal(blob,i,gen):
    h=fnv(blob);mask=(1<<64)-1
    raw=struct.pack('<8s6Q',b'PZREGC01',gen,h,gen^mask,h^mask,(gen-1)%2,4097+i)
    return raw+struct.pack('<Q',fnv(raw))+bytes(448)
def row(g,p,i):return struct.unpack('<16Q',g.memory(p+REG+0x100+i*128,128))
def tomb(i,ver):return struct.pack('<8s6I',b'PZDEAD03',3,4097+i,0,0,ver,0)+bytes(4608-32)
def stage(raw,mode,ps,a=None,bb=None):
    z=bytearray(raw);boot=boot_packages(mode)
    fs=b.r.a.volume(b.r.a.files(boot,(0,1)))
    # Replace only the pinned boot-test fixture PZFS image. Keep every byte
    # of registry banks unchanged across fresh UEFI boots.
    z[:64*S]=fs[:64*S]
    for i,n in enumerate((a,bb)):
        at=(128+16*i)*S;z[at:at+4608]=ps[n] if n else bytes(4608)
    return bytes(z)
def written(raw,i,gen,pkg):
    z=bytearray(raw);at=(64+i*32+(gen-1)%2*16)*S
    z[at:at+5120]=seal(pkg,i,gen)+pkg
    return bytes(z)
def run(mod,ps,raw,mode,want,updates=(),ram=256):
    efi,_=image(mod,mode);v.c.EFI=efi;v.c.IMG=k.disk(efi);v.c.READY=v.READY
    t=time.monotonic()
    with contextlib.closing(v.Guest(ram,False,initial=raw)) as g:
        original=v.c.expected_map
        def mapping(base,sections,p,d):
            result=original(base,sections,p,d);mask=b.q(g,p,b.C+8)
            for i in range(4):
                if mask>>i&1:
                    x=p+b.ROOTS+i*b.STEP+6*P;result[x]=(x,False,False)
            return result
        with patch.object(v.c,'expected_map',mapping),patch.object(v,'pe',b.pe),patch.object(b,'SIZE',SIZE),patch.object(v.ipc_check,'trace',b.legacy_trace):
            p,base,sections,bounds,*_=v.ready(g)
        print('MOUNT',mode,[row(g,p,i)[:11] for i in (0,1)],flush=True)
        b.r.a.check_screen(g,p,3,0)
        try:
            b.wait(g,p,bounds,lambda:b.q(g,p,b.ROOTS+b.STEP+4*P+0x48)==1 and b.hb(g,p,0)>2 and all(b.hb(g,p,i)>3 for i in want),timeout=15)
        finally:
            print('ROWS',mode,[row(g,p,i)[:11] for i in (0,1)], 'queue',struct.unpack('<4Q',g.memory(p+REG+0x300,32)),flush=True)
        assert b.cap(g,p,4)[:5]==(1,4,1,1018,1)
        b.live(g,p,0,boot_packages(mode)[0])
        for i,n in want.items():b.live(g,p,i,ps[n])
        for i in (2,3):
            if i not in want:b.empty(g,p,i)
        with patch.object(b.r.a.sc,'COUNT',4):trace=b.r.a.sc.trace(g,p)
        for i,n in want.items():
            threshold=3000 if struct.unpack_from('<I',ps[n],12)[0]==4097 else 2400
            assert any(j==i and vec==128 and x['RAX']==0x2a and x['RIP']>=0x8000000000+threshold for j,vec,err,sw,x in trace)
            assert not any(j==i and vec==6 for j,vec,*_ in trace)
        assert not any(j==1 and vec==6 for j,vec,*_ in trace)
        if mode=='live_upgrade':
            assert b.row(g,p,2)[0]==2 and b.row(g,p,2)[5]==1
            assert b.row(g,p,3)[0]==1 and b.row(g,p,3)[5]==0
            assert b.pool(g,p,2)[2:5]==(2,1,0)
            assert b.pool(g,p,3)[2:5]==(1,0,0)
            assert any(j==1 and vec==128 and x['RAX']==0x28 for j,vec,err,sw,x in trace)
        expected=raw
        for i,gen,n in updates:expected=written(expected,i,gen,ps[n] if isinstance(n,str) else n)
        disk=g.disk.read_bytes()
        if disk!=expected:
            print('DIFF sector',[i for i in range(len(disk)//S) if disk[i*S:(i+1)*S]!=expected[i*S:(i+1)*S]][:60],flush=True)
        assert disk==expected
        assert b.q(g,p,REG+8)==1
        stats={x.get('device'):x['stats'] for x in g.qmp('query-blockstats')}
        d=stats['ide1-hd0'];n=len(updates)
        actual=tuple(d[key] for key in ('wr_bytes','wr_operations','flush_operations','failed_wr_operations'))
        assert actual==(n*11*S,n*11,n*3,0),actual
        assert stats['ide0-hd0']['wr_bytes']==0
        # For each running identity independently check the mounted package
        # record and authenticated resident body bytes.
        for slot,name in want.items():
            pkg=ps[name];i,rights,length,ver=struct.unpack_from('<4I',pkg,12);idx=i-4097
            observed=row(g,p,idx)
            assert observed[1:5]==(ver,rights,length,1),observed
            assert g.memory(p+REG+0x1000+idx*0x2000,4608)==pkg
        if mode=='missing':assert row(g,p,0)[4]==3 and row(g,p,0)[7]==3
        if mode in ('uninstall','tombstone','tomb_stale','query_tomb'):
            assert row(g,p,0)[:5]==(3,3,0,0,2)
        print('QMP writes/operations/flush/errors',actual,flush=True)
        print('PASS',mode,'runtime slots',want,'transactions',len(updates),'disk SHA256',hashlib.sha256(disk).hexdigest(),f'{time.monotonic()-t:.3f}s',flush=True)
        return disk
def suite(first=False):
    if not FIX.exists():create()
    mod,ps=fixtures();raw=b.r.a.volume(b.r.a.files(boot_packages('install'),(0,1)))
    raw=run(mod,ps,stage(raw,'install',ps,'a2','b3'),'install',{2:'a2',3:'b3'},[(0,1,'a2'),(1,1,'b3')])
    if first:return
    for mode,a,want,updates in [
        ('launch',None,{2:'a2',3:'b3'},[]),
        ('upgrade','a3',{2:'a3',3:'b3'},[(0,2,'a3')]),
        ('query',None,{2:'a3',3:'b3'},[]),
        ('stale','a2',{2:'a3',3:'b3'},[]),
        ('invalid','invalid',{2:'a3',3:'b3'},[]),
        ('rights','badrights',{2:'a3',3:'b3'},[]),
        ('uninstall',None,{2:'b3'},[(0,3,tomb(0,3))]),
        ('tombstone',None,{2:'b3'},[]),
        ('query_tomb',None,{2:'b3'},[]),
        ('tomb_stale','a3',{2:'b3'},[]),
        ('reinstall','a4',{2:'a4',3:'b3'},[(0,4,'a4')]),
        ('launch',None,{2:'a4',3:'b3'},[])]:
        raw=run(mod,ps,stage(raw,mode,ps,a),mode,want,updates)
    # An unchanged EFI and complete disk image across a second fresh boot.
    before=raw;raw=run(mod,ps,raw,'launch',{2:'a4',3:'b3'});assert raw==before
    # Corrupt the newest signed body but recompute the noncryptographic seal;
    # mount must reject it, not accidentally regard the checksum as authority.
    corrupt=bytearray(ps['a4']);corrupt[4150]^=1
    raw=written(raw,0,4,bytes(corrupt))
    raw=run(mod,ps,stage(raw,'tombstone',ps),'tombstone',{2:'b3'})
    # Remove both usable A banks; unrelated B still launches.
    raw=written(raw,0,3,bytes(corrupt))
    run(mod,ps,stage(raw,'missing',ps),'missing',{2:'b3'})
if __name__=='__main__':
    if '--live-upgrade' in sys.argv:
        mod,ps=fixtures()
        raw=b.r.a.volume(b.r.a.files(boot_packages('live_upgrade'),(0,1)))
        raw=written(written(raw,0,1,ps['a2']),1,1,ps['b3'])
        raw=run(mod,ps,stage(raw,'live_upgrade',ps,'a3'),'live_upgrade',{2:'a3',3:'b3'},[(0,2,'a3')],384)
    else:suite('--first' in sys.argv)
