"""External package placement, disposable signing fixtures and public verification."""
from pathlib import Path
import sys,struct,json,hashlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os39'))
import programs39 as base,client
from registry_abi import U,VA,d,q
from cryptography.hazmat.primitives.asymmetric import padding,rsa
from cryptography.hazmat.primitives import hashes
f=base.f
TALLY=0x40200001
THERM=0x40300002
START=64
SPAN=152
SLOTS=16
PUBLIC=HERE/'public.json'
def application(ident,version,step,converter=False):
    # Standalone code, constants, initialized writable segment. Nothing in the
    # resident image references a sample identity, name, entry or instruction.
    title='Thermal' if converter else 'Tally'
    color=0xffb65e if converter else 0x70e6c6
    ro=struct.pack('<I4s12s',ident,b'PZ40',title.encode().ljust(12,b' '))
    ro+=struct.pack('<5I12s',318 if converter else 10,84,300,308,0x182f48,(title+' v'+str(version)).encode().ljust(12,b' '))
    ro+=client.control(12,14,270,52,color,6,0,'0000 C' if converter else 'Count v'+str(version))
    ro+=client.control(12,75,270,52,color,6,0,'0000 F' if converter else '0000')
    ro+=client.control(12,139,270,36,color,4)
    ro+=client.control(12,184,270,54,color,6,0,'F7 reset')
    a=f.k.Bytes();h,L,j=a.h,a.l,a.r
    def op(x):h('6a%02x58 cd80'%x)
    def check(x=0):h('4883f8%02x 7402 0f0b'%(x&255))
    def draw(k):
        h('488db5'+d(0x500+128*k)+'488dbd00010000 6a1059 f348a5 bb'+d(k))
        j('e8','who');op(0x38);check()
    h('48bd'+q(U)+'48be'+q(VA+0x14000+20)+'488dbd00010000 6a0459 f348a5 488dbd00050000 6a4059 f348a5')
    # A client cannot invoke any package management operation, even when
    # it supplies the manager's selector, subject and generation.
    for k in range(9,14):
        h('c785d8000000'+d(k)+'6a1059 6a015a');op(0x3e);check(-13)
    for k in (0x2a,0x2b,0x2d):
        h('6a1059 6a015a');op(k);check(-13)
    h('c785d800000000000000 48c7454808000000')
    j('e8','who');op(0x32);check()
    if not converter:draw(0)
    draw(3)
    h('49bc'+q(VA+0x15000))
    L('display');h('418b0424 488dbd'+d(0x52b if converter else 0x5ab));j('e8','digits')
    if converter:
        draw(0)
        h('418b0424 6bc009 31d2 6a0559 f7f1 83c020 488dbdab050000');j('e8','digits')
    h('418b0424 898518060000')
    draw(1);draw(2)
    h('48c7457801000000')
    L('event');h('48ff4540');op(1);j('e8','who');op(0x36)
    for key,name in [(1,'close'),(65,'zero'),(0x148,'add'),(0x150,'subtract')]:
        h('3d'+d(key));j('0f84',name)
    j('e9','event')
    L('add');h('418b0424 83c0%02x 83f864'%step);j('0f86','save')
    h('6a6458');j('e9','save')
    L('subtract');h('418b0424 83e8%02x'%step);j('0f83','save')
    L('zero');h('31c0')
    L('save');h('41890424 48ff4558');j('e9','display')
    L('close');op(0x35);op(2);h('0f0b')
    L('who');h('488b4d10 488b5500 c3')
    L('digits');h('6a0459 6a0a5b')
    L('digit');h('31d2 f7f3 80c230 8817 48ffcf ffc9');j('0f85','digit');h('c3')
    raw=a.finish()
    return message(ident,version,8,ident>>20&15,raw,ro,struct.pack('<I',20 if converter else 0))

def message(ident,version,rights,signer,rx,ro,rw,entry=0):
    if not (0<=entry<len(rx)<=65536 and 0<len(ro)<=4096 and 0<len(rw)<=4096):raise ValueError('segments')
    header=struct.pack('<8s10I',b'PZAPP006',6,ident,rights,len(rx),version,signer,entry,len(ro),len(rw),0)
    header+=struct.pack('<12I',5,0x4000,256,65536,4,0x14000,65792,4096,6,0x15000,69888,4096)
    return header.ljust(256,b'\0')+rx.ljust(65536,b'\0')+ro.ljust(4096,b'\0')+rw.ljust(4096,b'\0')
def policy(keys,epoch,count,mask):
    return struct.pack('<8s3Q',b'PZKEY004',epoch,count,mask).ljust(256,b'\0')+b''.join(keys[1:count+1]).ljust(2048,b'\0')
def fixture_messages(keys):
    out={'keys0001':(0,policy(keys,1,1,0)),'keys0002':(0,policy(keys,2,3,0)),
         'revoke.pzkeys':(0,policy(keys,3,3,2)),'restore-key':(0,policy(keys,4,3,0))}
    for ver,n in [(1,1),(2,5),(3,10),(4,20)]:
        out['tally%d.pzapp'%ver]=(2,application(TALLY,ver,n))
    out['thermal.pzapp']=(3,application(THERM,1,1,True))
    for name,off,value,k in [('wrong-owner',28,3,3),('wrong-rights',16,0x88,2),('invalid-entry',32,65536,2),
                             ('invalid-name',65800,0,2),('invalid-manifest',65792,THERM,2)]:
        data=bytearray(out['tally2.pzapp'][1]);struct.pack_into('<I',data,off,value)
        out[name]=(k,bytes(data))
    return out
def create():
    # Keep the original platform key for Notes, Goals and the non-UI control.
    private={i:rsa.generate_private_key(public_exponent=65537,key_size=2048) for i in (0,2,3)}
    keys=[k for k in range(4)]
    keys[1]=bytes.fromhex(json.loads(base.FILE.read_text())['keys'][1])
    for i,k in private.items():keys[i]=k.public_key().public_numbers().n.to_bytes(256,'little')
    sigs={name:private[k].sign(data,padding.PKCS1v15(),hashes.SHA256())[::-1].hex() for name,(k,data) in fixture_messages(keys).items()}
    with PUBLIC.open('x') as out:json.dump(dict(keys=[k.hex() for k in keys],signatures=sigs),out,indent=2);out.write('\n')
def packages(export=False):
    _,ps=base.packages()
    obj=json.loads(PUBLIC.read_text())
    keys=list(map(bytes.fromhex,obj['keys']))
    for name,(k,data) in fixture_messages(keys).items():
        sig=bytes.fromhex(obj['signatures'][name])
        rsa.RSAPublicNumbers(65537,int.from_bytes(keys[k],'little')).public_key().verify(sig[::-1],data,padding.PKCS1v15(),hashes.SHA256())
        ps[name]=data+sig
        if name.endswith(('.pzapp','.pzkeys')):
            path=HERE/name
            if export:
                with path.open('xb') as out:out.write(ps[name])
            assert path.read_bytes()==ps[name]
    f.CASES['catalog36'].append(f.policy('keys0002'))
    base.prev.m.TX['catalog36'].append('keys0002')
    return keys[0],ps
FILES=('tally1.pzapp','thermal.pzapp','tally2.pzapp','tally3.pzapp','revoke.pzkeys','tally4.pzapp')
def media(blobs):
    if len(blobs)>SLOTS:raise ValueError('too many packages')
    image=bytearray(8388608);image[:8]=b'PZNV0038'
    for i,data in enumerate(blobs):
        if len(data) not in (74240,2560):raise ValueError('invalid distribution size')
        off=(START+i*SPAN)*512
        image[off:off+len(data)]=data
    return bytes(image)
if __name__=='__main__':
    if '--create' in sys.argv:create()
    mod,ps=packages('--export' in sys.argv)
    for n in FILES:print(n,len(ps[n]),hashlib.sha256(ps[n]).hexdigest())
