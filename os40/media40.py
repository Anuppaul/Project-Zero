"""External lab creation and offline staging. All package actions run in the guest."""
from lab40 import *
import media37,argparse,fcntl

def provision(trust):
    mod,ps=packages()
    if trust:
        mod=(trust/'root.le').read_bytes()
        if len(mod)!=256 or not mod[0]&1 or not mod[-1]&128:raise ValueError('root modulus')
        root=dist.rsa.RSAPublicNumbers(65537,int.from_bytes(mod,'little')).public_key()
        platform=ps['keys0001'][256:512]
        for i,name in enumerate(('keys0001','keys0002'),1):
            blob=(trust/(name+'.pzkeys')).read_bytes()
            if len(blob)!=2560:raise ValueError('policy size')
            root.verify(blob[2304:][::-1],blob[:2304],dist.padding.PKCS1v15(),dist.hashes.SHA256())
            epoch,count,mask=struct.unpack_from('<3Q',blob,8)
            if epoch!=i or mask or blob[256:512]!=platform or not (i<=count<=8) or (i==1 and count!=1):
                raise ValueError('invalid bootstrap policy')
            keys=[blob[j*256:j*256+256] for j in range(1,count+1)]
            if len(set(keys))!=count or any(not (k[0]&1 and k[255]&128) for k in keys):raise ValueError('publisher keys')
            if dist.policy([mod]+keys,epoch,count,mask)!=blob[:2304]:raise ValueError('policy metadata')
            ps[name]=blob
    return mod,ps

def stage(path,files):
    nv=path/'nv.img'
    original=nv.read_bytes()
    if len(original)!=8388608 or original[:8]!=b'PZNV0038':raise ValueError('wrong media')
    temp=path/'incoming.tmp'
    first=dist.START*512
    end=first+dist.SLOTS*dist.SPAN*512
    payload=dist.media([p.read_bytes() for p in files])
    with temp.open('xb') as out:
        out.write(original[:first]+payload[first:end]+original[end:])
        out.flush();os.fsync(out.fileno())
    temp.replace(nv)
    print('Staged',len(files),'files on NVMe',t.sha(nv.read_bytes()))

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['prepare','stage','check','run'])
    cli.add_argument('directory',type=Path)
    cli.add_argument('files',nargs='*',type=Path)
    cli.add_argument('--trust',type=Path,help='public bootstrap folder for a new lab')
    opts=cli.parse_args()
    if opts.action!='stage' and opts.files:cli.error('only stage takes package paths')
    if opts.action!='prepare' and opts.trust:cli.error('only prepare takes a trust profile')
    path=opts.directory.absolute()
    if opts.action=='prepare':
        mod,ps=provision(opts.trust)
        path.mkdir(mode=0o700)
        with profile():state,raw=install(path,1,mod,ps)
        shutil.copyfile(v.c.VARS,path/'vars.fd')
        (path/'nv.img').write_bytes(dist.media([] if opts.trust else [ps[k] for k in dist.FILES]))
        (path/'root.le').write_bytes(mod)
        print('Prepared R40 desktop',t.sha(raw),flush=True)
        return
    if path.stat().st_mode&0o077:raise ValueError('use a private lab directory')
    probe=opts.action=='check'
    with (path/'work.img').open('rb') as disk:
        fcntl.flock(disk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if opts.action=='stage':return stage(path,opts.files)
        mod=(path/'root.le').read_bytes()
        assert len(mod)==256 and (path/'nv.img').stat().st_size==8388608
        with Service() as srv:
            efi,_=market.image(mod,srv.config,srv.key)
            real=subprocess.Popen
            def start(args,**kwargs):
                if '-machine' in args:
                    args=args[:]
                    args[args.index('-cpu')+1]+=',+aes,+rdrand'
                    args[args.index('-netdev')+1]='user,id=pznet0,ipv6=off'
                    args+=hardware(path,'uans')
                return real(args,**kwargs)
            esp=path/'esp.img'
            with esp.open('xb') as out:
                try:
                    out.write(f.k.disk(efi));out.flush()
                    with patch.object(media37,'H',HERE),patch.object(subprocess,'Popen',start):
                        media37.run(path,probe)
                finally:esp.unlink()
            print('R40 desktop exited, authenticated sessions',srv.peer.accepted,'requests',len(srv.peer.inbox))
if __name__=='__main__':main()
