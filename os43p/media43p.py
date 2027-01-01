"""Owner launcher for disposable persistent Q35 labs. No host filesystem backend."""
import argparse,fcntl,json,sys
from lab43p import *
from media43i import Owner,regular,FIXED

def prepare(root,n):
    b.capacity(n)
    root.mkdir(mode=0o700)
    with fixture(root,n) as m:
        Model(m).execute('format')
        assert m.raw==(root/'work.img').read_bytes()
        info=dict(profile='R43-I',resident='R43-P',sectors=n,eui=m.eui,pair=m.pair.hex(),frame=m.frame,
                  anchor=m.anchor.hex(),spent=m.info['spent'].hex(),catalog=m.catalog.hex(),
                  immutable={name:sha((root/name).read_bytes()) for name in FIXED})
        with (root/'lab43p.json').open('x') as f:json.dump(info,f,sort_keys=True,indent=2)
        print('PREPARED',n,m.frame)

def session(m,keys,screen,args):
    if args.expansion:
        from expand43p import expansion,disks,add,topology as ports
        from primary43p import members,insert as return_drive
        attached=[]
        for idx,path in enumerate(disks(m)):
            if path.exists():
                regular(path)
                attached.append(idx)
        vm=expansion(m,attached)
    elif args.primary_bay:
        from primary43p import primary,members,insert as return_drive
        vm=primary(m,20,32)
    elif args.bay or args.replacement:
        from replacement43p import bay,device,eject,insert,trace
        spare=regular(m.path/'newctl.img') if args.replacement else None
        if spare and spare.stat().st_size!=(m.sectors-33-FIRST+8)*512:
            raise ValueError('wrong spare capacity')
        vm=bay(m,spare)
    else:
        vm=live(m,depth=args.queues or k.SLOTS)
    with vm as x:
        def drained():
            def ready():
                return not x.u(U+0xbf0) and (not x.u(U+0xe10) or x.u(U+252)==1)
            x.wait(ready,'storage completion',3600)
            before=x.u(U+64)
            x.wait(lambda:ready() and x.u(U+64)>=before+3,'completion redraw',3600)
        def drive(seq):
            for key in seq:
                if key.startswith('add:'):
                    if not args.expansion:raise ValueError('select --expansion')
                    pages=int(key[4:])
                    if not 1<=pages<=(1<<26)-1:raise ValueError('invalid physical page count')
                    if ports(x) or any(p.exists() or p.is_symlink() for p in disks(m)):
                        raise FileExistsError('expansion media already exist')
                    for idx in range(2):add(m,x,idx,pages)
                    print('HOTADD',pages,ports(x),flush=True)
                elif key in ('primary-unplug','primary-return'):
                    if not (args.primary_bay or args.expansion):raise ValueError('select --primary-bay for this topology')
                    if key=='primary-unplug':
                        if not x.u(k.MOUNT) or x.u(k.MASK)!=3 or x.u(k.ONLINE)!=3:
                            raise ValueError('a mounted synchronized pair is required')
                        x.start()
                        x.g.qmp('device_del',id=members(x)[0]['qdev_id'])
                        x.wait(lambda:not members(x) and x.u(k.ONLINE)==2 and ui(x)[1][5]==2,'primary promotion',120)
                    else:
                        if members(x) or x.u(k.ONLINE)!=2:raise ValueError('no detached primary')
                        return_drive(m,x,m.disk,'back'+str(x.u(k.SWITCHES)))
                    print('ADMISSION',key,x.u(k.LIMIT),x.u(k.ONLINE),x.u(k.SWITCHES),flush=True)
                elif key in ('bay-eject','bay-insert'):
                    if not args.bay:raise ValueError('start with --bay to change the lab hardware')
                    drained()
                    if ui(x)[0]!=12:raise ValueError('mount the volume and return to its file list')
                    if key=='bay-eject':
                        if not device(x):raise ValueError('the bay is empty')
                        eject(x,trace(x,'before'))
                    else:
                        if device(x):raise ValueError('eject the previous device first')
                        insert(m,x,'newctl')
                elif key=='synced':
                    if not (args.bay or args.primary_bay or args.expansion):raise ValueError('a managed bay is required')
                    x.wait(lambda:x.u(k.AUTOOK) and not x.u(k.AUTOJOB) and x.u(k.ONLINE)==3 and
                           ui(x)[2].startswith(b'Mirror rebuilt'),'automatic rebuild',600)
                    print('SYNCED',x.u(k.AUTOOK),x.u(k.ATTEMPTS),x.u(k.REBUILT),x.u(k.LIMIT))
                elif key=='wait':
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
    topology=p.add_mutually_exclusive_group()
    topology.add_argument('--expansion',action='store_true',help='managed primary plus two online capacity bays')
    topology.add_argument('--primary-bay',action='store_true',help='managed primary, flat secondary with 32 queues')
    topology.add_argument('--queues',type=int,choices=range(2,k.SLOTS+1),help='queue grant per flat controller')
    topology.add_argument('--bay',action='store_true',help='managed PCIe slot with original mirror')
    topology.add_argument('--replacement',action='store_true',help='boot with the replacement made by bay-insert')
    args=p.parse_args()
    root=args.directory.absolute()
    if root.resolve()!=root or ',' in str(root):p.error('use a direct path without commas')
    with platform('tcg'),lab.profile(),ExitStack() as stack:
        if args.action=='prepare':
            if args.keys or args.screen or args.bay or args.primary_bay or args.expansion or args.queues or args.replacement:p.error('use session options only with session')
            return prepare(root,args.sectors)
        with regular(root/'lab43p.json').open() as manifest:
            fcntl.flock(manifest,fcntl.LOCK_EX|fcntl.LOCK_NB)
            info=json.load(manifest)
            if info.get('resident')!='R43-P':raise ValueError('use a resident R43-P deployment')
            out=None
            if args.screen:
                if not args.keys:p.error('provide keys for a single screenshot')
                out=stack.enter_context(args.screen.open('xb'))
            with lab.Service() as srv:session(Owner(root,info,srv),args.keys,out,args)
if __name__=='__main__':main()
