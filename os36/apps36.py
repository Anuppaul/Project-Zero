"""Literal signed clients. Test signing keys exist only in the fixture generator."""
from lab36 import *
import client
from registry_abi import U,VA,d,q
import fixtures,json
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
FILE=z.HERE/'public.json'
original=fixtures.messages
NAMES=['notes036','goals036','plain036']
def application(i):
    ident=0x5600+i
    msg=fixtures.package(ident,1,13 if i<2 else 5,1)
    # Reuse all original segment, heap and SDK assertions before entering UI.
    end=256+struct.unpack_from('<I',msg,20)[0]
    body=bytearray(msg[msg.index(bytes.fromhex('48bf0010000080000000 488b4f10 488b17 48ffca')):end])
    old=body.index(bytes.fromhex('48ffc3 48ff4740 483b5f40'))
    body[old:old+5]=bytes([233])+struct.pack('<i',len(body)-old-5)
    a=f.k.Bytes();a.raw.extend(bytes(32)+body)
    h,L,j=a.h,a.l,a.r
    def br(cc,n):j('0f'+cc,n)
    def go(n):j('e9',n)
    def op(n,expect=0):
        h('6a'+f'{n:02x}'+'58cd80')
        if expect is not None:h('4883f8'+f'{expect&255:02x}'+'74020f0b')
    def store(off,value):h('c787'+d(off)+d(value))
    h('48bf'+q(U)+'488b4f10 488b17')
    op(0x30,-13);op(0x31,-13)
    h('48ffca');op(0x32,-13);h('48ffc2 4883f101');op(0x32,-13);h('4883f101')
    if i==2:
        op(0x32,-13);op(0x36,-13);op(0x38,-13);op(0x39,-13);op(0x3a,-13)
        h('48c7477801000000')
        L('idle');h('48ff4740 6a0158cd80');go('idle')
    else:
        op(0x32,-22)
        h('488daf00050000')
        j('488d35','preset')
        h('57 51 4881c700010000 6a0459 f348a5 4889ef b980000000 f348a5 59 5f')
        op(0x32);op(0x32,-17)
        h('31db');store(276,9);op(0x38,-22)
        store(276,7);store(284,85);op(0x38,-22);op(0x39,-22)
        store(284,1);store(288,2);op(0x38,-22)
        store(296,255);op(0x39,-84)
        store(288,1);store(292,1);op(0x38,-22)
        store(284,3);store(296,0x95a6e0);op(0x38,-22)
        store(276,5);op(0x38,-22)
        h('31db')
        L('mount');j('e8','submit');h('ffc3 83fb08');br('82','mount')
        h('48c7477801000000');go('events')
        L('activate')
        if not i:
            # Snapshot / restore a note, including its selection, in app memory.
            h('57 51 4889ee 4881c7000a0000 83bd1803000000');br('84','copy')
            h('4887fe')
            L('copy');h('6a1059 f348a5 59 5f')
        else:
            # Toggle completion, set the progress target for F5.
            h('b864000000 83bd1803000000');br('84','target')
            h('31c0')
            L('target');h('898598020000 bb05000000');j('e8','submit')
        h('83b51803000001')
        captions=(b'Capture',b'Restore') if not i else (b'Done',b'Undo')
        mask=int.from_bytes(captions[0],'little')^int.from_bytes(captions[1],'little')
        h('48b8'+q(mask)+'48318528030000 c3')
        client.emit(a)
        L('preset')
        accent=0x6bdfc4 if i==0 else 0xf8bb7c
        a.raw.extend(struct.pack('<5I12s',12+312*i,48,300,410,0x1c3046 if not i else 0x202d49,b'NOTES       ' if not i else b'GOALS       '))
        for args in [(10,78,272,104,accent,7,0,'Hello বাংলা' if not i else 'কর্ম তালিকা'),
                     (10,196,34,46,accent,2,0,'',b'F2'),(54,196,34,46,accent,2,1,'',b'F6'),
                     (98,196,34,46,accent,1,0,'',b'F3'),
                     (10,330,272,32,accent,4,0,'',b'F5'),(146,196,136,46,accent,3,80 if not i else 60,'',b'MOVE'),
                     (10,256,272,60,accent,8,0,'Capture' if not i else 'Done',b'F7'),
                     (10,8,272,60,accent,6,0,'Notebook' if not i else 'Today')]:
            a.raw.extend(client.control(*args))
        # The chart occupies the heading control on the second client.
        if i:a.raw[-128:]=client.control(10,8,272,60,accent,5,0,bytes([20,50,30,75,92,65,55,80]))
    raw=a.finish();assert len(raw)<=8192
    hdr=bytearray(msg[:256]);struct.pack_into('<I',hdr,20,len(raw))
    return bytes(hdr)+raw.ljust(65536,bytes(1))+msg[65792:]
def messages(keys):
    return {'keys0001':original(keys)['keys0001'],**{name:(1,application(i)) for i,name in enumerate(NAMES)}}
def packages():
    obj=json.loads(FILE.read_text());keys=list(map(bytes.fromhex,obj['keys']))
    ps={}
    for name,(k,msg) in messages(keys).items():
        sig=bytes.fromhex(obj['signatures'][name])
        rsa.RSAPublicNumbers(65537,int.from_bytes(keys[k],'little')).public_key().verify(sig[::-1],msg,padding.PKCS1v15(),hashes.SHA256())
        ps[name]=msg+sig
    f.CASES['catalog36']=[f.policy('keys0001')]+[f.imp(x) for x in NAMES]
    f.CASES['desktop36']=[(0x27,0x5600,2),'wait','wait',(0x27,0x5601,3),(0x27,0x5602,4)]
    f.MODES=tuple(f.CASES)
    m.TX['catalog36']=['keys0001',*NAMES]
    return keys[0],ps
if __name__=='__main__':
    if '--create' in sys.argv:
        with patch.object(fixtures,'FILE',FILE),patch.object(fixtures,'messages',messages):fixtures.create()
    else:packages()
