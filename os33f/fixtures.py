"""External signed fixture construction. Private keys exist only in memory."""
from pathlib import Path
import json,struct
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
from layout import ALPHA,BETA,GAMMA,prev
FILE=Path(__file__).with_name('public.json')
def package(i,ver,rights,key,entry=32):
    old=prev.package(i,ver,rights)
    n=struct.unpack_from('<I',old,20)[0]
    # Real heap syscalls, first with a stale capability, then outside quota.
    tail=bytearray()
    def h(code):tail.extend(bytes.fromhex(code))
    def resize(pages,result=0):
        h(f'6a{pages:02x}5b 6a2f58 cd80 4883f8{result&255:02x} 74020f0b')
    h('48bf0010000080000000 488b4f10 488b17 48ffca')
    resize(1,-13);h('48ffc2');resize(8,-22);resize(7)
    h('48be0080010080000000 48833e00 74020f0b 48c70644332211')
    h('c686ff6f00007a')
    resize(1);resize(7)
    h('80beff6f000000 74020f0b 48813e44332211 74020f0b')
    resize(2);h('c78600100000'+struct.pack('<I',i).hex())
    if i==0x5100:h('488b8600200000 0f0b') # read the discarded third page
    h('48bf0040010080000000 813f'+struct.pack('<I',i).hex()+'74020f0b 4881c700100000 833f1174020f0b 48837f080074020f0b 48ff07 6a2d58 6a1059 6a015a cd80 4883f8f3 74020f0b')
    tail+=old[32:32+n]
    pages=16 if i in (ALPHA,0x500b) else (1+i%15)
    end=pages*4096-len(tail)-(0 if pages==16 else 19)
    raw=bytearray(end)
    steps=[entry]+[4096*n+7 for n in range(1,pages)]+[end]
    for start,dest in zip(steps,steps[1:]):
        raw[start:start+5]=bytes([233])+struct.pack('<i',dest-start-5)
    raw+=tail
    header=struct.pack('<8s10I',b'PZAPP006',6,i,rights,len(raw),ver,key,entry,4,4,0)
    header+=struct.pack('<12I',5,0x4000,256,65536,4,0x14000,65792,4096,6,0x15000,69888,4096)
    return header.ljust(256,b'\0')+raw.ljust(65536,b'\0')+struct.pack('<I',i).ljust(4096,b'\0')+bytes([17])+bytes(4095)
def messages(keys):
    def policy(epoch,ids,mask):
        return struct.pack('<8s3Q',b'PZKEY004',epoch,len(ids),mask).ljust(256,b'\0')+b''.join(keys[i] for i in ids).ljust(2048,b'\0')
    out={}
    for name,epoch,ids,mask in [('keys0001',1,[1],0),('keys0002',2,[1,2],0),('keys0003',3,[1,2],1),('unrevoke',4,[1,2],0),('duplkeys',4,[1,2,1],1),('swapkeys',4,[2,1],1)]:
        out[name]=(0,policy(epoch,ids,mask))
    for name,i,ver,rights,k in [('alpha001',ALPHA,1,5,1),('beta0001',BETA,1,1,1),('gamma001',GAMMA,1,1,1),('oldkey02',ALPHA,2,1,1),('alpha002',ALPHA,2,1,2),('alpha003',ALPHA,3,5,2),('beta0002',BETA,2,5,2)]:
        out[name]=(k,package(i,ver,rights,k,32+ver))
    for name,off,num in [('badlimit',20,65537),('badentry',32,65536),('badflags',48,7)]:
        msg=bytearray(out['alpha002'][1]);struct.pack_into('<I',msg,off,num);out[name]=(2,bytes(msg))
    for i in range(1,13):
        out[f'scale{i:03d}']=(1,package(0x5000+i,1,5,1))
    out['fault001']=(1,package(0x5100,1,5,1))
    alt=bytearray(out['alpha001'][1]);alt[256+12]=17
    out['altalpha']=(1,bytes(alt))
    return out
def create():
    private=[rsa.generate_private_key(public_exponent=65537,key_size=2048) for _ in range(3)]
    keys=[k.public_key().public_numbers().n.to_bytes(256,'little') for k in private]
    sigs={name:private[k].sign(msg,padding.PKCS1v15(),hashes.SHA256())[::-1].hex() for name,(k,msg) in messages(keys).items()}
    with FILE.open('x') as f:json.dump(dict(keys=[k.hex() for k in keys],signatures=sigs),f,indent=2);f.write('\n')
def fixtures():
    raw=json.loads(FILE.read_text());keys=list(map(bytes.fromhex,raw['keys']))
    blobs={}
    for name,(k,msg) in messages(keys).items():
        sig=bytes.fromhex(raw['signatures'][name])
        rsa.RSAPublicNumbers(65537,int.from_bytes(keys[k],'little')).public_key().verify(sig[::-1],msg,padding.PKCS1v15(),hashes.SHA256())
        blobs[name]=msg+sig
    for name,src in [('wrongkey','keys0003'),('badsig01','alpha002')]:
        v=bytearray(blobs[src]);v[-15]^=1;blobs[name]=bytes(v)
    blobs['badbound']=blobs['badident']=blobs['alpha002']
    return keys[0],blobs
if __name__=='__main__':create()
