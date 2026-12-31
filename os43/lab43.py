"""Disposable VM fixture, external observation only."""
import native43 as native,recovery43
from check42 import *
import lab42
HERE=native.HERE
def init(path,n,mod,ps,srv,sign=None):
    state,raw=install(path,n,mod,ps)
    (path/'nv.img').write_bytes(dist.media([ps[k] for k in dist.FILES]))
    pair=os.urandom(16)
    img,l=native.image(mod,srv.config,srv.key,pair,sign is not None)
    if sign:img=sign(img)
    first=initial(img)
    selector,labels=recovery43.selector(pair,digest(first) if sign else None)
    if sign:selector=sign(selector)
    for mirror,file in [(False,'release.img'),(True,'rescue.img')]:
        data=bytearray(64<<20) if mirror else boot42.media.make(selector,True)
        data[51200000:51200512]=native.claim(pair,mirror)
        pos=bank_offset(0);data[pos:pos+abi.BANK]=first
        assert not any(bank(data,1))
        (path/file).write_bytes(data)
    shutil.copyfile(v.c.VARS,path/'vars.fd')
    assert enroll(state,first)==anchor42(first)
    print('SEED',len(img),t.sha(img),'selector',len(selector),t.sha(selector),'anchor',anchor42(first).hex(),flush=True)
    return raw,img,l

@contextlib.contextmanager
def vm(path,n,raw,mirror=True,secure=False,svga=True,extra=()):
    real=subprocess.Popen
    def attach(args,**kw):
        if '-machine' in args:
            args=args[:]
            if mirror:args+=['-drive','format=raw,if=ide,index=1,id=rescue,cache=writeback,werror=report,rerror=report,file='+str(path/'rescue.img')]
            if secure:
                args[args.index('-machine')+1]='q35,accel=tcg,smm=on'
                args+=['-device','piix3-ide,id=legacy,addr=0a']
                for i,arg in enumerate(args[:]):
                    if 'if=ide,index=2,' in arg:
                        args[i]=arg.replace('if=ide,index=2,','if=none,id=work,')
                        args+=['-device','ide-hd,bus=legacy.1,unit=0,drive=work']
                    for num,dev in enumerate(('release','rescue')):
                        if 'if=ide,index='+str(num)+',' in arg:
                            args[i]=arg.replace('if=ide,index='+str(num)+',','if=none,')
                            args+=['-device','virtio-blk-pci,drive='+dev+(',bootindex=1' if not num else ',bootindex=2')]
                args+=['-global','driver=cfi.pflash01,property=secure,value=on']
                args=[s.replace('OVMF_CODE_4M.fd','OVMF_CODE_4M.secboot.fd') for s in args]
                assert any('secboot.fd' in a for a in args)
            args+=list(extra)
        return real(args,**kw)
    with patch.object(subprocess,'Popen',attach),lab42.machine(path,n,raw,svga) as g:
        yield g

def serial(path):return (path/'serial.log').read_bytes()
