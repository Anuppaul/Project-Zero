"""Signed CPL3 migration and context isolation workload with external QMP checks."""
from verify import *
from registry_abi import U,VA,d,q
import fixtures,json
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
FILE=HERE/'public.json'
base_messages=fixtures.messages
base_manager=f.manager
def program(ident):
    msg=fixtures.package(ident,1,5,1)
    raw=bytearray(32)
    def h(code):raw.extend(bytes.fromhex(code))
    # Capture first entry before loading per-task rounding modes and x87 data.
    h('48bf'+q(U)+'480fae8700020000')
    h('c74770'+d(0x1f80|((ident&3)<<13))+'0fae5770')
    h('c74774'+d(0x37f|((ident&3)<<10))+'d96f74')
    h('c74778'+d(ident)+'db4778')
    for r in range(16):
        h('48b8'+q((ident<<32)|0xbabe0000|r)+('664c' if r>=8 else '6648')+
          '0f6e'+f'{192+(r%8)*8:02x}'+('6645' if r>=8 else '66')+'0f6c'+f'{192+9*(r%8):02x}')
    h('480fae8700040000')
    h('488b4f10 488b17 48be'+q(VA+0x18000)+'bd08000000')
    def resize(n):h(f'6a{n:02x}5b 6a2f58 cd80 4885c0 74020f0b')
    start=len(raw)
    resize(1);h('48833e00 74020f0b 48c70644332211')
    resize(7);h('80beff6f000000 74020f0b c686ff6f00007a 48813e44332211 74020f0b')
    resize(0);h('ffcd 7500');assert len(raw)-start<128;raw[-1]=(start-len(raw))&255
    # Preserve the v6 capability, heap, SDK and segment checks including UD2.
    end=256+struct.unpack_from('<I',msg,20)[0]
    body=bytearray(msg[msg.index(bytes.fromhex('48bf0010000080000000 488b4f10 488b17 48ffca')):end])
    old=body.index(bytes.fromhex('48ffc3 48ff4740 483b5f40'))
    body[old:old+5]=bytes([233])+struct.pack('<i',len(body)-old-5)
    raw.extend(body)
    start=len(raw)
    # Record the APIC IDs actually observed by user mode. Exercise timer exits.
    h('48bf'+q(U)+'b801000000 0fa2 c1eb18 480fab5f58')
    h('b9'+d(2000000)+'ffc9 75fc')
    h('db577c 817f7c'+d(ident)+'74020f0b 480fae8700060000')
    h('57 488db7a0040000 488dbfa0060000 b920000000 fc f348a7 5f 74020f0b')
    h('8b8718060000 3b4770 74020f0b 668b8700060000 663b4774 74020f0b')
    h('48ff4740 6a0158cd80 e9');h(d(start-len(raw)-4))
    assert len(raw)<4096
    header=bytearray(msg[:256]);struct.pack_into('<I',header,20,len(raw))
    return bytes(header)+raw.ljust(65536,bytes(1))+msg[65792:]
def messages(keys):
    return {'keys0001':base_messages(keys)['keys0001'],
            **{f'work000{i}':(1,program(0x5300+i)) for i in range(4)}}
def manager(mode):
    if mode!='move34':return base_manager(mode)
    # Three live tasks, then a hole and its reuse. All status checks trap.
    raw=bytearray()
    def h(code):raw.extend(bytes.fromhex(code))
    h('48bf'+q(U)+'6878563412 6a1059 6a015a')
    h('48bb'+b'work0003'.hex()+'6a2a58cd80 4885c0 74020f0b')
    h('bb00530000 bd02000000');start=len(raw)
    h('6a2758cd80 4839e8 74020f0b ffc3 ffc5 83fd05 7200')
    raw[-1]=(start-len(raw))&255
    wait='6a785d 6a0158cd80 48ffcd 75f6'
    h(wait+'6a015e 6a025b 6a2858cd80 4885c0 74020f0b')
    h(wait+'bb03530000 6a2758cd80 4883f802 74020f0b')
    h('c6474801 48ff4740 6a0158cd80 ebf5')
    assert len(raw)<=160
    return bytes(raw)
def packages():
    data=json.loads(FILE.read_text());keys=list(map(bytes.fromhex,data['keys']))
    mod=keys[0];ps={}
    for name,(i,msg) in messages(keys).items():
        sig=bytes.fromhex(data['signatures'][name])
        rsa.RSAPublicNumbers(65537,int.from_bytes(keys[i],'little')).public_key().verify(sig[::-1],msg,padding.PKCS1v15(),hashes.SHA256())
        ps[name]=msg+sig
    names=['work000'+str(i) for i in range(4)]
    f.CASES['seed34']=[f.policy('keys0001')]+[f.imp(x) for x in names[:3]]
    f.CASES['move34']=[f.imp(names[3])]+[(0x27,0x5300+i,i+2) for i in range(3)]+['wait','close','wait',(0x27,0x5303,2)]
    f.MODES=tuple(f.CASES)
    m.TX.update(seed34=['keys0001']+names[:3],move34=names[3:])
    return mod,ps,names
def validate(g,p,cs,meta,n):
    assert b.row(g,p,2)[0]==2
    assert qwords(g,p+0x418010,2)==(4 if n==4 else 2,1)
    visits=qwords(g,p+0x418100,16)
    assert visits[2:5]==((2,6,12) if n==4 else (2,2,3))
    pre=[]
    for i,ident in [(2,0x5303),(3,0x5301),(4,0x5302)]:
        addr=m.arena(g,p)[32*i+4]&0xfffff000
        page=g.memory(addr,4096)
        pre.append(b.q(g,p,0x374000+256*i+24))
        assert struct.unpack_from('<Q',page,88)[0]==visits[i]
        clean=page[512:1024]
        assert clean[:5]==bytes.fromhex('7f03000000') and clean[24:28]==bytes.fromhex('801f0000')
        assert not any(clean[32:416])
        assert struct.unpack_from('<I',page,124)[0]==ident
        expected=b''.join(struct.pack('<Q',(ident<<32)|0xbabe0000|r)*2 for r in range(16))
        for fx in (page[1024:1536],page[1536:2048],g.memory(p+0x415000+512*i,512)):
            assert fx[160:416]==expected and fx[4]==128
            assert struct.unpack_from('<H',fx)[0]==0x37f|((ident&3)<<10)
            assert struct.unpack_from('<I',fx,24)[0]==0x1f80|((ident&3)<<13)
            assert fx[32:42]==struct.pack('<QH',ident<<49,0x3fff+14)
    assert all(pre) and meta[24]>1,pre
    assert b.q(g,p,MEM+40)==112
    print('PASS live migration, clean reuse, x87, MXCSR, 16 XMM registers, CPUID masks',visits[2:5],'timer preemptions',pre)
def main(n):
    mod,ps,names=packages()
    with tempfile.TemporaryDirectory() as state,patch.object(f,'manager',manager):
        assert m.nv(state,mod)==m.genesis(mod)
        raw=run(n,mod,ps,m.medium('seed34',ps),'seed34',{},state)
        run(n,mod,ps,m.medium('move34',ps,raw),'move34',{2:names[3],3:names[1],4:names[2]},state,stress=validate)
if __name__=='__main__':
    if '--create' in sys.argv:
        with patch.object(fixtures,'messages',messages),patch.object(fixtures,'FILE',FILE):fixtures.create()
    else:main(int(sys.argv[1]))
