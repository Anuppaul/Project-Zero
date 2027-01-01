"""Owner launcher for disposable persistent Q35 labs. No host filesystem backend."""
import argparse,fcntl,json,sys
from lab43m import *
from media43i import Owner,regular,FIXED

def prepare(root,n):
    b.capacity(n)
    root.mkdir(mode=0o700)
    with fixture(root,n) as m:
        Model(m).execute('format')
        assert m.raw==(root/'work.img').read_bytes()
        info=dict(profile='R43-I',resident='R43-M',sectors=n,eui=m.eui,pair=m.pair.hex(),frame=m.frame,
                  anchor=m.anchor.hex(),spent=m.info['spent'].hex(),catalog=m.catalog.hex(),
                  immutable={name:sha((root/name).read_bytes()) for name in FIXED})
        with (root/'lab43m.json').open('x') as f:json.dump(info,f,sort_keys=True,indent=2)
        print('PREPARED',n,m.frame)

def session(m,keys,screen):
    with live(m) as x:
        def drained():
            def ready():
                return not x.u(U+0xbf0) and (not x.u(U+0xe10) or x.u(U+252)==1)
            x.wait(ready,'storage completion',3600)
            before=x.u(U+64)
            x.wait(lambda:ready() and x.u(U+64)>=before+3,'completion redraw',3600)
        def drive(seq):
            for key in seq:
                if key=='wait':
                    drained()
                elif key.startswith('+') or key.startswith('app:') or x.u(U+0xe10):
                    direct=key.removeprefix('+')
                    x.direct(direct.removeprefix('app:'),direct.startswith('app:'))
                else:
                    x.direct(key)
                    settle(x,3600)
                print('DESK',key,*ui(x)[:3],ui(x)[3][:28],*sizes(x),x.u(k.STATUS),x.u(k.PROGRESS),x.u(k.STATUS+k.STRAND),x.u(k.PROGRESS+k.STRAND),flush=True)
            with presented(x):x.frame('session')
            if screen:
                from PIL import Image
                with Image.open(x.g.base/'screen.ppm') as image:image.save(screen,format='PNG')
                screen.flush()
            x.start()
        if keys:drive(keys)
        else:
            print('One or more QEMU key names per line. EOF closes the session.',flush=True)
            for line in sys.stdin:
                if line.strip():drive(line.split())
        drained()
        assert x.g.disk.read_bytes()==m.raw,'stay inside the volume during a lab session'
    print('ROOT',user_nv(m).hex())

def main():
    if not __debug__:raise SystemExit('run with assertions enabled')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('prepare','session'))
    p.add_argument('directory',type=Path)
    p.add_argument('keys',nargs='*')
    p.add_argument('--sectors',type=int,default=524293)
    p.add_argument('--screen',type=Path)
    args=p.parse_args()
    root=args.directory.absolute()
    if root.resolve()!=root or ',' in str(root):p.error('use a direct path without commas')
    with platform('tcg'),lab.profile(),ExitStack() as stack:
        if args.action=='prepare':
            if args.keys or args.screen:p.error('keys and --screen are for sessions only')
            return prepare(root,args.sectors)
        with regular(root/'lab43m.json').open() as manifest:
            fcntl.flock(manifest,fcntl.LOCK_EX|fcntl.LOCK_NB)
            info=json.load(manifest)
            if info.get('resident')!='R43-M':raise ValueError('use a resident R43-M deployment')
            out=None
            if args.screen:
                if not args.keys:p.error('provide keys for a single screenshot')
                out=stack.enter_context(args.screen.open('xb'))
            with lab.Service() as srv:session(Owner(root,info,srv),args.keys,out)
if __name__=='__main__':main()
