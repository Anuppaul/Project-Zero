"""Offline layout for a publisher. Signing takes place outside this tool."""
import distribution40 as dist
import argparse,struct
from pathlib import Path
def application(signer,number,title,version,rights,entry,rx,ro,rw):
    if not (2<=signer<=8 and 1<=number<=0xfffff):raise ValueError('publisher or identity')
    if not (0<version<=0xffffffff and rights&8 and rights&~29==0):raise ValueError('version or rights')
    if not (1<=len(title)<=12 and title.isascii() and title.isprintable() and title[0]!=' '):
        raise ValueError('title')
    ident=((1024+signer)<<20)|number
    manifest=struct.pack('<I4s12s',ident,b'PZ40',title.encode().ljust(12,b' '))
    return dist.message(ident,version,rights,signer,rx,manifest+ro,rw,entry)

def seal(body,signature,modulus):
    if (body[:8],len(body)) not in [(b'PZAPP006',73984),(b'PZKEY004',2304)]:raise ValueError('record')
    if len(modulus)!=256 or not modulus[-1]&128 or not modulus[0]&1:raise ValueError('RSA-2048')
    pub=dist.rsa.RSAPublicNumbers(65537,int.from_bytes(modulus,'little')).public_key()
    pub.verify(signature,body,dist.padding.PKCS1v15(),dist.hashes.SHA256())
    return body+signature[::-1]

def policy(epoch,mask,moduli):
    if not 0<epoch<1<<64 or not 0<=mask<1<<len(moduli) or mask&1:raise ValueError('epoch or mask')
    if not 1<=len(moduli)<=8 or len(set(moduli))!=len(moduli):raise ValueError('count or duplicate')
    if any(len(k)!=256 or not k[0]&1 or not k[-1]&128 for k in moduli):raise ValueError('RSA-2048')
    return dist.policy([None]+moduli,epoch,len(moduli),mask)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='action',required=True)
    app=sub.add_parser('app')
    for name in ['publisher','number','version','rights','entry']:app.add_argument(name,type=lambda s:int(s,0))
    app.add_argument('title')
    for field in ['rx','ro','rw','output']:app.add_argument(field,type=Path)
    sign=sub.add_parser('seal')
    for field in ['body','signature','modulus','output']:sign.add_argument(field,type=Path)
    pol=sub.add_parser('policy')
    pol.add_argument('epoch',type=int);pol.add_argument('mask',type=int)
    pol.add_argument('output',type=Path);pol.add_argument('moduli',nargs='+',type=Path)
    args=cli.parse_args()
    if args.action=='app':
        blob=application(args.publisher,args.number,args.title,args.version,args.rights,args.entry,
                         args.rx.read_bytes(),args.ro.read_bytes(),args.rw.read_bytes())
    elif args.action=='policy':blob=policy(args.epoch,args.mask,[p.read_bytes() for p in args.moduli])
    else:blob=seal(args.body.read_bytes(),args.signature.read_bytes(),args.modulus.read_bytes())
    with args.output.open('xb') as out:out.write(blob)
    print(args.output.name,len(blob),dist.hashlib.sha256(blob).hexdigest())
