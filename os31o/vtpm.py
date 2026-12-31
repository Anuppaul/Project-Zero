"""External, disposable QEMU configuration. No hardware TPM or network listener."""
import contextlib,fcntl,os,socket,subprocess,json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
USR=ROOT/'vm-lab/root/usr'
SWTPM=os.environ.get('SWTPM',str(USR/'bin/swtpm'))
def environment():
    env=os.environ.copy()
    lib=USR/'lib/x86_64-linux-gnu/swtpm'
    if lib.is_dir():
        env['LD_LIBRARY_PATH']=os.pathsep.join(filter(None,(str(lib),env.get('LD_LIBRARY_PATH'))))
    return env

def accelerator(requested):
    if requested not in ('auto','kvm','tcg'):raise ValueError(requested)
    if requested=='tcg':return requested
    cmd=[os.environ['QEMU'],'-L',os.environ['QEMU_DATA'],'-machine','q35,accel=kvm',
         '-nodefaults','-display','none','-S','-qmp','stdio']
    result=subprocess.run(cmd,input=b'{"execute":"qmp_capabilities"}\n{"execute":"query-kvm"}\n{"execute":"quit"}\n',
                          capture_output=True,timeout=12)
    if result.returncode:
        reason=result.stderr.decode(errors='replace').strip()
        if requested=='kvm' or 'failed to initialize kvm' not in reason.lower():
            raise RuntimeError(reason)
        print('KVM unavailable:',reason,flush=True)
        return 'tcg'
    if not any(json.loads(line).get('return',{}).get('enabled') is True for line in result.stdout.splitlines()):
        raise RuntimeError('KVM startup succeeded without QMP confirmation')
    return 'kvm'

def control(sock,op,size):
    # swtpm control protocol only. Never send TPM commands on this channel.
    sock.settimeout(5)
    try:
        sock.sendall(op.to_bytes(4,'big'))
        reply=bytearray()
        while len(reply)<size:
            chunk=sock.recv(size-len(reply))
            if not chunk:raise ConnectionError('incomplete swtpm control reply')
            reply.extend(chunk)
        return int.from_bytes(reply,'big')
    finally:sock.setblocking(True)

def finish(emu,sock):
    # Normal QEMU exit closes the data channel. An abandoned launch may
    # never create one, so --terminate alone cannot reap that emulator.
    try:
        try:rc=emu.wait(timeout=1)
        except subprocess.TimeoutExpired:
            try:
                if control(sock,3,4)!=0:raise RuntimeError('swtpm shutdown failed')
            except ConnectionError:pass  # peer already closed, still check exit
            rc=emu.wait(timeout=8)
        if rc:raise RuntimeError('swtpm exited %d: %s'%(rc,emu.stderr.read().decode(errors='replace')))
    finally:
        if emu.poll() is None:emu.kill();emu.wait()

@contextlib.contextmanager
def device(state,model='tpm-tis'):
    if model not in ('tpm-tis','tpm-crb'):raise ValueError(model)
    if state is None:
        yield [],()
        return
    directory=Path(state).absolute()
    if directory.is_symlink() or directory.stat().st_mode&0o077 or ',' in str(directory):
        raise ValueError('use a private swtpm state directory')
    lock=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        left,right=socket.socketpair()
        with left,right:
            fd=left.fileno()
            args=[SWTPM,'socket','--tpm2','--tpmstate','dir='+str(directory),'--terminate',
                  '--flags','not-need-init','--ctrl','type=unixio,clientfd='+str(fd)]
            with subprocess.Popen(args,pass_fds=(fd,),env=environment(),
                    stdout=subprocess.DEVNULL,stderr=subprocess.PIPE) as emu:
                left.close()
                try:
                    capabilities=control(right,1,8)
                    if capabilities&3!=3:raise RuntimeError('swtpm missing init or shutdown capability')
                    yield ['-chardev','socket,id=chrtpm,fd='+str(right.fileno()),
                           '-tpmdev','emulator,id=tpm0,chardev=chrtpm',
                           '-device',model+',tpmdev=tpm0'],(right.fileno(),)
                finally:finish(emu,right)
    finally:os.close(lock)

def check(query,accel,model):
    kvm=query('query-kvm')
    if kvm['enabled']!=(accel=='kvm'):raise RuntimeError(kvm)
    devices=query('query-tpm')
    if model is None:
        if devices:raise RuntimeError(devices)
    else:
        if len(devices)!=1:raise RuntimeError(devices)
        t=devices[0]
        if (t['id'],t['model'],t['options']['type'],t['options']['data']['chardev'])!=('tpm0',model,'emulator','chrtpm'):
            raise RuntimeError(t)
    print('QMP',accel,'KVM enabled',kvm['enabled'],'TPM',devices,flush=True)
