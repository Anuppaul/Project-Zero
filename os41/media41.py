"""Dedicated R41 lab. Local ephemeral ESP, reusable catalog, two display devices."""
from lab41 import *
import media37,argparse,fcntl,select,json
from media40 import provision,stage

def check(proc,base,vga):
    def receive():
        while select.select([proc.stdout],[],[],15)[0]:
            packet=json.loads(proc.stdout.readline())
            if 'event' not in packet:return packet
        raise TimeoutError('QMP')
    def command(name,**args):
        proc.stdin.write(json.dumps(dict(execute=name,arguments=args)).encode()+b'\n')
        packet=receive()
        assert 'return' in packet,packet
    assert 'QMP' in receive()
    command('qmp_capabilities')
    with Image.open(HERE/('standard.png' if vga else 'launcher.png')) as im:
        target=im.convert('RGB').tobytes()
        size=im.size
    deadline=time.monotonic()+100
    with tempfile.TemporaryDirectory() as d:
        fn=str(Path(d)/'display.ppm')
        while time.monotonic()<deadline:
            time.sleep(.5)
            command('screendump',filename=fn)
            with Image.open(fn) as image:
                if image.size==size and image.convert('RGB').tobytes()==target:break
        else:raise TimeoutError('launcher frame')
    command('quit')
    assert proc.wait(timeout=10)==0
    print('PASS dedicated desktop',size,t.sha(target),'disk',t.sha((base/'work.img').read_bytes()))

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['prepare','stage','check','run'])
    cli.add_argument('directory',type=Path)
    cli.add_argument('files',nargs='*',type=Path)
    cli.add_argument('--trust',type=Path,help='public bootstrap folder for a new lab')
    cli.add_argument('--vga',action='store_true',help='use standard VGA instead of SVGA II')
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
        print('Prepared R41 desktop',t.sha(raw),flush=True)
        return
    if path.stat().st_mode&0o077:raise ValueError('use a private lab directory')
    probe=opts.action=='check'
    with (path/'work.img').open('rb') as disk:
        fcntl.flock(disk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if opts.action=='stage':return stage(path,opts.files)
        mod=(path/'root.le').read_bytes()
        assert len(mod)==256 and (path/'nv.img').stat().st_size==8388608
        with Service() as srv:
            efi,_=display.image(mod,srv.config,srv.key)
            real=subprocess.Popen
            def start(args,**kwargs):
                if '-machine' in args:
                    args=args[:]
                    args[args.index('-cpu')+1]+=',+aes,+rdrand'
                    args[args.index('-netdev')+1]='user,id=pznet0,ipv6=off'
                    if not opts.vga:args[args.index('VGA,romfile=')]='vmware-svga,romfile='
                    args+=hardware(path,'uans')
                return real(args,**kwargs)
            esp=path/'esp.img'
            with esp.open('xb') as out:
                try:
                    out.write(f.k.disk(efi));out.flush()
                    with patch.object(media37,'check',lambda proc,base:check(proc,base,opts.vga)),patch.object(subprocess,'Popen',start):
                        media37.run(path,probe)
                finally:esp.unlink()
            print('R41 desktop exited, authenticated sessions',srv.peer.accepted,'requests',len(srv.peer.inbox))
if __name__=='__main__':main()
