"""Signed CPL3 stress programs and QMP checks, no private fixture keys stored."""
from check import *
import fixtures
import json
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
FILE=HERE/'stress.json'
base_messages=fixtures.messages
def program(ident):
    msg=fixtures.package(ident,1,5,1)
    raw=bytearray(32)
    def h(s):raw.extend(bytes.fromhex(s))
    # Read initial CPU in Ring 3. Detect migration or loss of any high GPR
    # across interrupts, INT80 transitions or heap mutations.
    h('48bf'+q(U)+'b801000000 0fa2 c1eb18 895f58')
    for r in range(8):h('49'+f'{184+r:02x}'+q((ident<<32)|0xabcd0000|r))
    h('488b4f10 488b17 48be'+q(VA+0x18000)+'bd20000000')
    def resize(n):
        h(f'6a{n:02x}5b 6a2f58 cd80 4885c0 74020f0b')
    start=len(raw)
    resize(1)
    h('48833e00 74020f0b 48c70644332211')
    resize(7)
    h('80beff6f000000 74020f0b c686ff6f00007a 48813e44332211 74020f0b')
    resize(0)
    h('ffcd 7500');assert len(raw)-start<128;raw[-1]=(start-len(raw))&255
    resize(2)
    h('48833e00 74020f0b 48c70644332211 c78600100000'+d(ident))
    # Non-cooperative counted loop. No syscall can account for preemption
    # inside the loop. Exact final arithmetic and GPR canaries must survive.
    for _ in range(6):
        h('31c0 b9'+d(2000000)+'48ffc0 ffc9 75f9 483d'+d(2000000)+'74020f0b')
        h('6a0158cd80')
    for r in range(8):
        h('48b8'+q((ident<<32)|0xabcd0000|r)+'4939'+f'{192+r:02x}'+'74020f0b')
    h('b801000000 0fa2 c1eb18 3b5f58 74020f0b 48c7476001000000')
    raw.extend(msg[msg.index(bytes.fromhex('48bf0040010080000000')):256+struct.unpack_from('<I',msg,20)[0]])
    assert len(raw)<4096
    header=bytearray(msg[:256]);struct.pack_into('<I',header,20,len(raw))
    return bytes(header)+raw.ljust(65536,bytes(1))+msg[65792:]
def messages(keys):
    out={'keys0001':base_messages(keys)['keys0001']}
    for i in range(4):out[f'work000{i}']=(1,program(0x5200+i))
    stalled=bytearray(fixtures.package(0x5204,1,5,1))
    stalled[288:290]=bytes.fromhex('ebfe')
    out['stalled0']=(1,bytes(stalled))
    out['survive0']=(1,fixtures.package(0x5205,1,5,1))
    return out
def validate(g,p,cs,meta,n):
    assert n==4
    assert all(c[26]==97 for c in cs)
    assert meta[24]>=2 and meta[18]>0
    active,taken,returned,peak,failed,resize=qwords(g,p+MEM,6)
    assert (active,taken,returned,failed,resize)==(44,940,896,0,388)
    preempts=[]
    for slot in range(2,6):
        addr=m.arena(g,p)[slot*32+4]&0xfffff000
        assert qwords(g,addr+88,2)==((slot-1)%4,1)
        preempts.append(b.q(g,p,0x374000+256*slot+24))
    assert all(preempts),preempts
    print('PASS 128 heap cycles, 388 requests, per-task timer preemptions',preempts,'GPR canaries and CPUID verified')
def fixtures_for_stress():
    if '--create' in sys.argv:
        with patch.object(fixtures,'messages',messages),patch.object(fixtures,'FILE',FILE):fixtures.create()
        return
    data=json.loads(FILE.read_text());keys=list(map(bytes.fromhex,data['keys']))
    mod=keys[0];ps={}
    for name,(i,msg) in messages(keys).items():
        sig=bytes.fromhex(data['signatures'][name])
        rsa.RSAPublicNumbers(65537,int.from_bytes(keys[i],'little')).public_key().verify(sig[::-1],msg,padding.PKCS1v15(),hashes.SHA256())
        ps[name]=msg+sig
    names=['work000'+str(i) for i in range(4)]
    f.CASES['seed']=[f.policy('keys0001')]+[f.imp(x) for x in names[:3]]
    f.CASES['stress']=[f.imp(names[3])]+[(0x27,0x5200+i,i+2) for i in range(4)]
    f.CASES['watchdog']=[f.imp('stalled0'),f.imp('survive0'),(0x27,0x5204,2),(0x27,0x5205,3)]
    m.TX['watchdog']=['stalled0','survive0']
    f.MODES=tuple(f.CASES)
    m.TX.update(seed=['keys0001']+names[:3],stress=names[3:])
    return mod,ps,names
def main():
    if '--create' in sys.argv:
        fixtures_for_stress()
        return
    mod,ps,names=fixtures_for_stress()
    with tempfile.TemporaryDirectory() as state:
        assert m.nv(state,mod)==m.genesis(mod)
        raw=run(4,mod,ps,m.medium('seed',ps),'seed',{},state)
        raw=run(4,mod,ps,m.medium('stress',ps,raw),'stress',dict(enumerate(names,2)),state,stress=validate)
        run(4,mod,ps,m.medium('watchdog',ps,raw),'watchdog',{3:'survive0'},state)
if __name__=='__main__':main()
