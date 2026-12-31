"""External lab tools for a reusable, dedicated QEMU desktop. No guest scripting."""
from lab37 import *
from pathlib import Path
import argparse,os,shutil,socket,subprocess,json,select

def provision(base):
    # Never populate an existing directory, including a previously used lab.
    base.mkdir(mode=0o700)
    state=base/'tpm'
    state.mkdir(mode=0o700)
    mod,ps=packages()
    with profile():
        assert m.nv(str(state),mod)==m.genesis(mod)
        catalog=t.run(1,mod,ps,medium('catalog36',ps),'catalog36',{},str(state))
    work=desktop_media(catalog)
    efi=w.image(mod)[0]
    (base/'esp.img').write_bytes(f.k.disk(efi))
    (base/'work.img').write_bytes(work)
    shutil.copyfile(v.c.VARS,base/'vars.fd')
    print('Provisioned EFI',t.sha(efi),'desktop drive',t.sha(work),flush=True)

def check(proc,base):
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
    with Image.open(H/'launcher.png') as im:target=im.convert('RGB').tobytes()
    deadline=time.monotonic()+100
    with tempfile.TemporaryDirectory() as d:
        fn=str(Path(d)/'display.ppm')
        while time.monotonic()<deadline:
            time.sleep(.5)
            command('screendump',filename=fn)
            with Image.open(fn) as image:
                if image.size==(640,480) and image.convert('RGB').tobytes()==target:break
        else:raise TimeoutError('launcher frame')
    command('quit')
    assert proc.wait(timeout=10)==0
    print('PASS dedicated desktop VGA',t.sha(target),'disk',t.sha((base/'work.img').read_bytes()))

def run(base,probe):
    assert all((base/name).is_file() for name in ('esp.img','work.img','vars.fd'))
    assert (base/'tpm').is_dir()
    args=[str(Path(shutil.which(v.c.QEMU)).resolve())]
    if os.getenv('QEMU_DATA'):args+=['-L',os.path.abspath(os.environ['QEMU_DATA'])]
    args+=['-machine','pc,accel=tcg','-cpu','qemu64,+nx','-smp','1','-m','256',
           '-nodefaults','-nic','none','-no-reboot','-serial','null',
           '-drive','if=pflash,unit=0,format=raw,readonly=on,file='+str(Path(v.c.CODE).resolve()),
           '-drive','if=pflash,unit=1,format=raw,file=vars.fd',
           '-drive','format=raw,if=ide,index=0,snapshot=on,file=esp.img',
           '-drive','format=raw,if=ide,index=2,cache=writeback,file=work.img,werror=report,rerror=report']
    if probe:args+=['-display','none','-qmp','stdio']
    # The inherited NE2000 device talks only to an unconnected local peer.
    parent,nic=socket.socketpair()
    with parent,nic,m.attach(str(base/'tpm')):
        args+=['-netdev',f'socket,id=pznet0,fd={nic.fileno()}','-device',
               'ne2k_pci,netdev=pznet0,mac=52:54:00:31:09:01,romfile=','-device','VGA,romfile=']
        kw=dict(stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0) if probe else {}
        proc=subprocess.Popen(args,cwd=base,pass_fds=(nic.fileno(),),**kw)
        try:
            if probe:check(proc,base)
            else:assert proc.wait()==0
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','run','check'])
    parser.add_argument('directory',type=Path)
    opts=parser.parse_args()
    base=opts.directory.absolute()
    if opts.action=='prepare':provision(base)
    else:run(base,opts.action=='check')
