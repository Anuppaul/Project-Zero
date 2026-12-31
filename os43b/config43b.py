"""Probe only the local emulators and temporary directories. No guest or host TPM access."""
import os,subprocess,tempfile,sys,time,socket
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os31o'))
import vtpm

def main():
    if not __debug__:raise RuntimeError('assertions required')
    env=vtpm.environment()
    for command in (os.environ['QEMU'],vtpm.SWTPM):
        print(subprocess.check_output([command,'--version'],env=env,text=True).splitlines()[0])
    accel=vtpm.accelerator('auto')
    print('Selected',accel)
    if accel=='tcg':
        try:vtpm.accelerator('kvm')
        except RuntimeError as exc:print('PASS strict KVM refused:',exc)
        else:raise AssertionError('inconsistent KVM state')
    with tempfile.TemporaryDirectory() as td:
        state=Path(td)/'state'
        state.mkdir(mode=0o700)
        # Repeat the original path-based startup, independently of the new transport.
        sock=Path(td)/'control.sock'
        args=[vtpm.SWTPM,'socket','--tpm2','--tpmstate','dir='+str(state),
              '--ctrl','type=unixio,path='+str(sock),'--flags','not-need-init']
        with subprocess.Popen(args,env=env,stderr=subprocess.PIPE) as emu:
            until=time.monotonic()+5
            while not sock.exists() and emu.poll() is None and time.monotonic()<until:time.sleep(.02)
            if sock.exists():
                print('Path socket available')
                emu.terminate();emu.wait(timeout=5)
            elif emu.poll() is None:
                emu.kill();emu.wait();raise TimeoutError('swtpm path startup')
            else:print('Path socket failed:',emu.stderr.read().decode().strip())
        original=len(os.listdir('/proc/self/fd'))
        for i in range(3):
            with vtpm.device(state) as (args,handles):
                assert len(handles)==1 and not os.get_inheritable(handles[0])
                assert all('path=' not in x for x in args)
                with socket.fromfd(handles[0],socket.AF_UNIX,socket.SOCK_STREAM) as client:
                    assert client.getsockopt(socket.SOL_SOCKET,socket.SO_TYPE)==socket.SOCK_STREAM
                    client.getpeername()
                try:
                    with vtpm.device(state):raise AssertionError('concurrent writer')
                except BlockingIOError:pass
            assert len(os.listdir('/proc/self/fd'))==original
        print('PASS 3 socketpair cycles, second launch locked out, descriptors released')
        with patch.object(vtpm,'SWTPM',str(Path(td)/'missing')):
            try:
                with vtpm.device(state):raise AssertionError('missing swtpm')
            except FileNotFoundError:pass
        assert len(os.listdir('/proc/self/fd'))==original
        with vtpm.device(state):pass
        print('PASS failed startup released state lock and descriptors')
        for value in ('tpm-passthrough','unknown'):
            try:
                with vtpm.device(state,value):raise AssertionError('wrong model')
            except ValueError:pass
        state.chmod(0o755)
        try:
            with vtpm.device(state):raise AssertionError('public state')
        except ValueError:pass
        print('PASS unknown models and nonprivate emulator state refused')
if __name__=='__main__':main()
