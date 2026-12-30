"""External actual QEMU/OVMF TPM VM test; disposable TPM state, no host TPM."""
import os,sys,struct,tempfile,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os31n'))
from sign_vm_check import memory_file,SerialReader,qmp_command
from release_media import make
from tpm_probe import efi,MARK
def boot(mode,state,with_tpm=True):
    with tempfile.TemporaryDirectory(prefix='pz-tpm-vm-') as tmp:
        tmp=Path(tmp);proc=emu=None;fds=[]
        try:
            sock=tmp/'swtpm.sock'; serial=str(tmp/'serial')
            for suffix in ('.in','.out'):os.mkfifo(serial+suffix,0o600)
            rx=os.open(serial+'.out',os.O_RDWR|os.O_NONBLOCK);fds.append(rx)
            tx=os.open(serial+'.in',os.O_RDWR|os.O_NONBLOCK);fds.append(tx)
            disk=memory_file('pz-tpm-esp',make(efi(mode)));fds.append(disk)
            var=memory_file('pz-tpm-vars',Path(os.environ['OVMF_VARS']).read_bytes());fds.append(var)
            args=[os.environ['QEMU'],'-L',os.environ['QEMU_DATA'],'-machine','q35,accel=tcg','-cpu','qemu64,+nx','-m','256','-nodefaults','-display','none','-monitor','none','-qmp','stdio','-serial','pipe:'+serial,'-no-reboot','-nic','none',
                '-drive',f"if=pflash,unit=0,format=raw,readonly=on,file={os.environ['OVMF_CODE']}",
                '-drive',f'if=pflash,unit=1,format=raw,file=/proc/self/fd/{var}',
                '-drive',f'if=none,format=raw,id=esp,readonly=on,file=/proc/self/fd/{disk}',
                '-device','virtio-blk-pci,drive=esp,bootindex=1']
            if with_tpm:
                emu=subprocess.Popen([os.environ['SWTPM'],'socket','--tpm2','--tpmstate','dir='+str(state),'--ctrl','type=unixio,path='+str(sock),'--flags','not-need-init'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
                for _ in range(100):
                    if sock.exists():break
                    if emu.poll() is not None:raise RuntimeError(emu.stderr.read().decode())
                    time.sleep(.05)
                assert sock.exists()
                args+=['-chardev','socket,id=chrtpm,path='+str(sock),'-tpmdev','emulator,id=tpm0,chardev=chrtpm','-device','tpm-tis,tpmdev=tpm0']
            proc=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,pass_fds=(disk,var))
            import json
            assert 'QMP' in json.loads(proc.stdout.readline());qmp_command(proc,'qmp_capabilities')
            s=SerialReader(proc,rx);s.marker(MARK,45)
            result=struct.unpack('<QQ',s.take(16))
            qmp_command(proc,'quit');proc.wait(timeout=10)
            print(mode,'TPM',with_tpm,'receipt',result,flush=True)
            return result
        finally:
            if proc and proc.poll() is None:proc.kill();proc.wait()
            if emu and emu.poll() is None:emu.terminate();emu.wait(timeout=10)
            for fd in fds:os.close(fd)
def main():
    with tempfile.TemporaryDirectory(prefix='pz-tpm-state-') as state:
        assert boot('read',state,False)[0]==1
        assert boot('read',state)[0]==1
        assert boot('define',state)[0]==0
        assert boot('increment',state)[0]==0
        status,a=boot('read',state);assert status==0 and a>0
        assert boot('increment',state)[0]==0
        status,b=boot('read',state);assert status==0 and b==a+1
        assert boot('read',state)==(0,b)
        print('PASS actual native TCG2 NV counter persisted across fresh QEMU and swtpm processes; missing TPM and undefined index denied',flush=True)
if __name__=='__main__':main()
