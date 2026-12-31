"""Private desktop with a fresh, loopback DTLS test peer for each boot."""
from lab39 import *
import media37,argparse,fcntl
HOME39=Path(__file__).resolve().parent

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['prepare','check','run'])
    cli.add_argument('directory',type=Path)
    opts=cli.parse_args()
    path=opts.directory.absolute()
    mod,ps=packages()
    if opts.action=='prepare':
        path.mkdir(mode=0o700)
        with profile():state,raw=install(path,1,mod,ps)
        shutil.copyfile(v.c.VARS,path/'vars.fd')
        (path/'nv.img').write_bytes(fixture38())
        print('Prepared R39 desktop',t.sha(raw),flush=True)
        return
    if path.stat().st_mode&0o077:raise ValueError('use a private lab directory')
    assert (path/'nv.img').stat().st_size==8388608
    probe=opts.action=='check'
    with (path/'work.img').open('rb') as disk,Service() as srv:
        fcntl.flock(disk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        efi,_=net39.image(mod,srv.config,srv.key)
        real=subprocess.Popen
        def start(args,**kwargs):
            if '-machine' in args:
                args=args[:]
                args[args.index('-cpu')+1]+=',+aes,+rdrand'
                args[args.index('-netdev')+1]='user,id=pznet0,ipv6=off'
                args+=hardware(path,'uans')
            return real(args,**kwargs)
        # Reuse R37's launch discipline. No pre-shared key on the durable data
        # drive, in command arguments or in the published component files.
        esp=path/'esp.img'
        with esp.open('xb') as out:
            try:
                out.write(f.k.disk(efi));out.flush()
                with patch.object(media37,'H',HOME39),patch.object(subprocess,'Popen',start):
                    media37.run(path,probe)
            finally:esp.unlink()
        print('R39 desktop exited, authenticated sessions',srv.peer.accepted,'requests',len(srv.peer.inbox))
if __name__=='__main__':main()
