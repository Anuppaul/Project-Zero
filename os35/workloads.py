"""Literal signed clients. Test signing keys exist only in the fixture generator."""
from lab import *
from registry_abi import U,VA,d,q
import fixtures,json
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
FILE=z.HERE/'public.json'
original=fixtures.messages
NAMES=['meter035','chart035','plain035']
def application(i):
    ident=0x5400+i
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
    def box(x,y,w,ht,c):
        for n,value in enumerate([x,y,w,ht,c]):store(256+4*n,value)
    h('48bf'+q(U)+'488b4f10 488b17')
    op(0x30,-13);op(0x31,-13)
    h('48ffca');op(0x32,-13);h('48ffc2 4883f101');op(0x32,-13);h('4883f101')
    if i==2:
        op(0x32,-13);op(0x36,-13)
        h('48c7477801000000')
        L('idle');h('48ff4740 6a0158cd80');go('idle')
    else:
        op(0x32,-22)
        store(0x80,48 if i==0 else 274);store(0x84,78 if i==0 else 183)
        store(0x88,312);store(0x8c,204)
        store(0x90,0x1c3046 if i==0 else 0x202d49)
        title=b'ACTIVITY    ' if i==0 else b'PERFORMANCE '
        for k in range(3):store(0x94+4*k,int.from_bytes(title[k*4:k*4+4],'little'))
        L('open');j('e8','geometry');op(0x32);op(0x32,-17)
        h('31db')
        store(264,0);op(0x33,-22)
        # Bound checks precede all damage and retained-list mutations.
        box(4,4,8,8,0);h('6a085b');op(0x33,-22)
        h('31db');store(256,0xffffffff);op(0x33,-22)
        fills=([(16,15,76,6,0x93aac6),(16,34,268,14,0x30465f),(16,34,114,14,0x66dabe),
                (16,72,110,6,0x93aac6),(16,91,268,14,0x30465f),(16,91,202,14,0x689cf5),
                (16,131,268,14,0x30465f),(16,131,149,14,0xf6ba76)] if not i else
               [(14,146,290,2,0x516682)]+[(18+38*r,146-v,24,v,0x74d9c7 if r==5 else 0x82a9ff)
                  for r,v in enumerate([48,76,61,98,83,125,106])])
        for k,args in enumerate(fills):
            box(*args);h('bb'+d(k));op(0x33)
        h('48c7477801000000')
        L('poll');h('48ff4740 6a0158cd80');op(0x36,None)
        h('4883f8f5');br('84','poll')
        h('4883f8f3');br('84','unfocused')
        h('4885c0');br('88','bad')
        h('48ff4758 48894760')
        for scan,label in [(0x14d,'right'),(0x14b,'left'),(0x148,'up'),(0x150,'down'),(13,'grow'),(12,'shrink'),(1,'close'),(0x2d,'bad'),(0x20,'exit'),(0x12,'erase'),(0x2e,'clip')]:
            h('3d'+d(scan));br('84',label)
        # One retained record changes, the rest of the app is untouched.
        h('6a025b')
        if not i:box(16,34,176,14,0xffbb78)
        else:box(56,35,24,111,0xefa873)
        op(0x33);go('poll')
        L('clip');h('6a075b');box(292,160,640,480,0xcf89fe);op(0x33);go('poll')
        L('erase');h('6a075b');op(0x37);go('poll')
        L('unfocused');h('48ff4768');go('poll')
        L('exit');h('6a0258cd80')
        L('bad');h('0f0b')
        L('close');op(0x35);op(0x36,-2);op(0x35,-2);h('48ff4770')
        L('closed');h('48ff4740 6a0158cd80');go('closed')
        for name,off,step in [('right',128,16),('left',128,-16),('up',132,-16),('down',132,16),('grow',136,16),('shrink',136,-16)]:
            L(name);h('8387'+d(off)+f'{step&255:02x}');j('e8','geometry');op(0x34,None)
            h('4885c0');br('84','poll')
            h('4883f8ea');br('85','bad')
            h('8387'+d(off)+f'{(-step)&255:02x}');go('poll')
        L('geometry');h('57 51 488db780000000 4881c700010000 b904000000 f348a5 59 5f c3')
    raw=a.finish();assert len(raw)<4096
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
    f.CASES['catalog35']=[f.policy('keys0001')]+[f.imp(x) for x in NAMES]
    f.CASES['desktop35']=[(0x27,0x5400,2),'wait','wait',(0x27,0x5401,3),(0x27,0x5402,4)]
    f.MODES=tuple(f.CASES)
    m.TX['catalog35']=['keys0001',*NAMES]
    return keys[0],ps
if __name__=='__main__':
    if '--create' in sys.argv:
        with patch.object(fixtures,'FILE',FILE),patch.object(fixtures,'messages',messages):fixtures.create()
    else:packages()
