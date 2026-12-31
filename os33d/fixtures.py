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
    # Run on both RX pages, read RO constant and initialized RW, test BSS,
    # write private RW, attempt unauthorized policy replacement and then SDK.
    raw=bytearray(4608)
    raw[entry:entry+5]=b'\xe9'+struct.pack('<i',4608-entry-5)
    raw+=bytes.fromhex('48bf0060000080000000 813f'+struct.pack('<I',i).hex()+'74020f0b 4881c700100000 833f1174020f0b 48837f080074020f0b 48ff07 6a2d58 6a0459 6a015a cd80 4883f8f3 74020f0b')
    raw+=old[32:32+n]
    header=struct.pack('<8s10I',b'PZAPP004',4,i,rights,len(raw),ver,key,entry,4,4,0)
    header+=struct.pack('<12I',5,0x4000,256,8192,4,0x6000,8448,4096,6,0x7000,12544,4096)
    return header.ljust(256,b'\0')+raw.ljust(8192,b'\0')+struct.pack('<I',i).ljust(4096,b'\0')+bytes([17])+bytes(4095)
def messages(keys):
    def policy(epoch,ids,mask):
        return struct.pack('<8s3Q',b'PZKEY004',epoch,len(ids),mask).ljust(256,b'\0')+b''.join(keys[i] for i in ids).ljust(2048,b'\0')
    out={}
    for name,epoch,ids,mask in [('keys0001',1,[1],0),('keys0002',2,[1,2],0),('keys0003',3,[1,2],1),('unrevoke',4,[1,2],0),('duplkeys',4,[1,2,1],1),('swapkeys',4,[2,1],1)]:
        out[name]=(0,policy(epoch,ids,mask))
    for name,i,ver,rights,k in [('alpha001',ALPHA,1,5,1),('beta0001',BETA,1,1,1),('gamma001',GAMMA,1,1,1),('oldkey02',ALPHA,2,1,1),('alpha002',ALPHA,2,1,2),('alpha003',ALPHA,3,5,2),('beta0002',BETA,2,5,2)]:
        out[name]=(k,package(i,ver,rights,k,32+ver))
    for name,off,num in [('badentry',32,8192),('badflags',48,7)]:
        msg=bytearray(out['alpha002'][1]);struct.pack_into('<I',msg,off,num);out[name]=(2,bytes(msg))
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
