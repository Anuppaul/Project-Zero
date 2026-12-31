"""Create or open a private offline R42 VM. Only 'prepare' constructs a seed."""
from lab42 import *
import argparse,json,fcntl,select,socket

def check(proc):
    def receive():
        while select.select([proc.stdout],[],[],20)[0]:
            packet=json.loads(proc.stdout.readline())
            if 'event' not in packet:return packet
        raise TimeoutError('QMP')
    def command(name,**args):
        proc.stdin.write(json.dumps(dict(execute=name,arguments=args)).encode()+b'\n')
        packet=receive()
        assert 'return' in packet,packet
    assert 'QMP' in receive()
    command('qmp_capabilities')
    with tempfile.TemporaryDirectory() as tmp:
        frame=str(Path(tmp)/'display.ppm')
        def match(name):
            with Image.open(HERE/(name+'.png')) as ref:
                wanted=ref.convert('RGB').tobytes()
            end=time.monotonic()+90
            while time.monotonic()<end:
                time.sleep(.4)
                command('screendump',filename=frame)
                with Image.open(frame) as im:
                    if im.size==(1280,960) and im.convert('RGB').tobytes()==wanted:
                        print('PASS offline desktop',name,t.sha(wanted),flush=True)
                        return
            raise TimeoutError(name)
        def press(key):
            command('send-key',keys=[dict(type='qcode',data=key)],**{'hold-time':80})
            time.sleep(.5)
        match('gen0')
        press('down');press('f5');match('preview1')
        press('f6');match('gen1')
        command('quit')
        assert proc.wait(timeout=15)==0

def run(path,probe):
    args=[str(Path(shutil.which(v.c.QEMU)).resolve())]
    if os.getenv('QEMU_DATA'):args+=['-L',os.path.abspath(os.environ['QEMU_DATA'])]
    args+=['-machine','pc,accel=tcg','-cpu','qemu64,+nx,+aes,+rdrand','-smp','2','-m','256',
           '-nodefaults','-nic','none','-serial','file:serial.log',
           '-drive','if=pflash,unit=0,format=raw,readonly=on,file='+str(Path(v.c.CODE).resolve()),
           '-drive','if=pflash,unit=1,format=raw,file=vars.fd',
           '-drive','format=raw,if=ide,index=0,cache=writeback,file=release.img,werror=report,rerror=report',
           '-drive','format=raw,if=ide,index=2,cache=writeback,file=work.img,werror=report,rerror=report']
    if probe:args+=['-display','none','-qmp','stdio']
    parent,nic=socket.socketpair()
    with parent,nic,m.attach(str(path/'tpm')):
        args+=['-netdev',f'socket,id=pznet0,fd={nic.fileno()}','-device',
               'ne2k_pci,netdev=pznet0,mac=52:54:00:31:09:01,romfile=','-device','vmware-svga,romfile=']
        args+=hardware(Path('.'),'uns')
        kw=dict(stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0) if probe else {}
        proc=subprocess.Popen(args,cwd=path,pass_fds=(nic.fileno(),),**kw)
        try:
            if probe:check(proc)
            else:assert proc.wait()==0
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['prepare','run','advance'])
    cli.add_argument('directory',type=Path)
    opts=cli.parse_args()
    path=opts.directory.absolute()
    if opts.action=='prepare':
        path.mkdir(mode=0o700)
        with profile(),Service() as srv:prepare(path,2,*packages(),srv)
        return
    if path.stat().st_mode&0o077:raise ValueError('use a private lab directory')
    for name in ('release.img','vars.fd','nv.img','work.img'):
        if not (path/name).is_file() or (path/name).is_symlink():raise ValueError(name)
    if not (path/'tpm').is_dir():raise ValueError('missing TPM')
    with (path/'work.img').open('rb') as disk:
        fcntl.flock(disk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(path,opts.action=='advance')
if __name__=='__main__':main()
