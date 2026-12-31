"""External actual QEMU/OVMF TPM VM test; disposable TPM state, no host TPM."""
import os,sys,struct,tempfile,subprocess,time,select,json,argparse
import vtpm
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os31n'))
from sign_vm_check import memory_file,SerialReader,qmp_command
from release_media import make
from tpm_probe import efi,MARK
def boot(mode,state,with_tpm=True,*,model='tpm-tis',accel='tcg'):
    with tempfile.TemporaryDirectory(prefix='pz-tpm-vm-') as tmp:
        tmp=Path(tmp);fds=[]
        try:
            serial=str(tmp/'serial')
            for suffix in ('.in','.out'):os.mkfifo(serial+suffix,0o600)
            rx=os.open(serial+'.out',os.O_RDWR|os.O_NONBLOCK);fds.append(rx)
            tx=os.open(serial+'.in',os.O_RDWR|os.O_NONBLOCK);fds.append(tx)
            disk=memory_file('pz-tpm-esp',make(efi(mode)));fds.append(disk)
            var=memory_file('pz-tpm-vars',Path(os.environ['OVMF_VARS']).read_bytes());fds.append(var)
            args=[os.environ['QEMU'],'-L',os.environ['QEMU_DATA'],'-machine','q35,accel='+accel,'-cpu','host' if accel=='kvm' else 'qemu64,+nx','-S','-m','256','-nodefaults','-display','none','-monitor','none','-qmp','stdio','-serial','pipe:'+serial,'-no-reboot','-nic','none',
                '-drive',f"if=pflash,unit=0,format=raw,readonly=on,file={os.environ['OVMF_CODE']}",
                '-drive',f'if=pflash,unit=1,format=raw,file=/proc/self/fd/{var}',
                '-drive',f'if=none,format=raw,id=esp,readonly=on,file=/proc/self/fd/{disk}',
                '-device','virtio-blk-pci,drive=esp,bootindex=1']
            with vtpm.device(state if with_tpm else None,model) as (devices,extra):
                with subprocess.Popen(args+devices,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE,bufsize=0,pass_fds=(disk,var,*extra)) as proc:
                    try:
                        if not select.select([proc.stdout],[],[],15)[0]:raise TimeoutError('QMP greeting')
                        hello=proc.stdout.readline()
                        if not hello:raise RuntimeError(proc.stderr.read().decode(errors='replace'))
                        assert 'QMP' in json.loads(hello)
                        qmp_command(proc,'qmp_capabilities')
                        vtpm.check(lambda cmd:qmp_command(proc,cmd),accel,model if with_tpm else None)
                        qmp_command(proc,'cont')
                        s=SerialReader(proc,rx);s.marker(MARK,65)
                        result=struct.unpack('<QQ',s.take(16))
                        qmp_command(proc,'quit')
                        assert proc.wait(timeout=10)==0
                    finally:
                        if proc.poll() is None:proc.kill();proc.wait()
            print(mode,'TPM',with_tpm,'receipt',result,flush=True)
            return result
        finally:
            for fd in fds:os.close(fd)

def main():
    if not __debug__:raise RuntimeError('assertions required')
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--accel',choices=('auto','tcg','kvm'),default='auto')
    cli.add_argument('--model',choices=('tpm-tis','tpm-crb'),default='tpm-tis')
    opts=cli.parse_args()
    accel=vtpm.accelerator(opts.accel)
    with tempfile.TemporaryDirectory(prefix='pz-tpm-state-') as state:
        def run(mode,present=True):
            return boot(mode,state,present,model=opts.model,accel=accel)
        assert run('read',False)==(1,0)
        assert run('read')==(1,0)
        assert run('define')==(0,0)
        assert run('increment')==(0,0)
        assert run('read')==(0,1)
        assert run('increment')==(0,0)
        assert run('read')==(0,2)
        assert run('define')==(1,0)
        assert run('read')==(0,2)
        print('PASS',opts.model,accel,'native TCG2 NV 1 -> 2 -> 2, fresh QEMU and swtpm per boot, missing TPM, undefined index and duplicate definition denied')
if __name__=='__main__':main()
