"""Unseen identity after the EFI is frozen, dynamic publisher enrollment and media swap."""
from check40 import *
import media40,publisher40 as pack,secrets

def key():return dist.rsa.generate_private_key(public_exponent=65537,key_size=2048)
def modulus(k):return k.public_key().public_numbers().n.to_bytes(256,'little')
def signed(body,k):return pack.seal(body,k.sign(body,dist.padding.PKCS1v15(),dist.hashes.SHA256()),modulus(k))
def run_new(path):
    root,first=key(),key()
    platform=packages()[1]['keys0001'][256:512]
    (path/'root.le').write_bytes(modulus(root))
    keys=[platform,modulus(first)]
    for i in [1,2]:(path/('keys000%d.pzkeys'%i)).write_bytes(signed(pack.policy(i,0,keys[:i]),root))
    mod,ps=media40.provision(path)
    state,raw=install(path,2,mod,ps)
    with Service() as srv:
        image,_=market.image(mod,srv.config,srv.key)
        second=key()
        number=secrets.randbelow(0xf0000)+0x10000
        ident=(0x403<<20)|number
        title='Step'+str(number)
        ps['enroll']=signed(pack.policy(3,0,keys+[modulus(second)]),root)
        assert modulus(second) not in image and title.encode() not in image
        for version in [7,8]:
            source=dist.application(ident,version,version)
            length,=struct.unpack_from('<I',source,20)
            size,=struct.unpack_from('<I',source,36)
            ro=source[65812:65792+size].replace(('Tally v%d'%version).encode().ljust(12),title.encode().ljust(12))
            body=pack.application(3,number,title,version,8,0,source[256:256+length],ro,bytes(4))
            ps[version]=signed(body,second)
            assert body[256:256+length] not in image
        nv=path/'nv.img';nv.write_bytes(dist.media([]))
        names=[7,'enroll']
        files=[]
        for name in names:
            file=path/str(name);file.write_bytes(ps[name]);files.append(file)
        media40.stage(path,files)
        with session40(path,2,mod,raw,state,srv) as args:
            assert v.c.EFI==image
            x=Trial(*args,ps,srv);x.setup(raw)
            x.select(0,rc=-74)
            x.select(1);x.apply('enroll')
            x.select(0);x.preview(7)
            # Change only the untrusted input fixture while the guest is paused.
            # Work disk, RAM, devices and TPM remain entirely guest controlled.
            x.stop()
            with nv.open('r+b') as out:
                out.seek(512*dist.START)
                out.write(ps[8]);out.flush();os.fsync(out.fileno())
            x.start();x.apply(7,-116)
            x.key('v');x.preview(8);x.apply(8)
            x.launch_app(2,2,8,0)
            x.key('up',True);x.app(2,8,8)
            x.check();x.stop()
            assert x.oracle.writes==169 and x.oracle.flush==7
        assert m.nv(state)==x.oracle.digest()
        print('PASS new publisher, random identity',hex(ident),'signed substitution rejected, reverified v8 launched on unchanged EFI')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,profile():run_new(Path(tmp))
