"""External VM fixture. Independent swtpm permanent state survives QEMU exits."""
import hashlib,os,contextlib,subprocess,socket,tempfile,struct
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
BIN=Path(os.getenv('SWTPM',ROOT/'vm-lab/root/usr/bin/swtpm'))
LIB=ROOT/'vm-lab/root/usr/lib/x86_64-linux-gnu/swtpm'
def sha(x):return hashlib.sha256(x).digest()
def genesis(mod):return sha(bytes(32)+sha(b'R33F'+mod))
@contextlib.contextmanager
def wire(state,control):
    a,b=socket.socketpair()
    with a,b:
        opts=['--ctrl','type=unixio,clientfd='+str(a.fileno())] if control else ['--fd',str(a.fileno())]
        env=dict(os.environ,LD_LIBRARY_PATH=str(LIB)+':'+os.getenv('LD_LIBRARY_PATH',''))
        proc=subprocess.Popen([str(BIN),'socket','--tpm2','--tpmstate','dir='+state,'--terminate','--flags','not-need-init']+opts,env=env,pass_fds=(a.fileno(),))
        a.close()
        try:yield b
        finally:
            b.close()
            try:assert proc.wait(timeout=4)==0
            except subprocess.TimeoutExpired:proc.terminate();proc.wait();raise
def nv(state,mod=None):
    with wire(state,False) as s:
        s.settimeout(5)
        def send(x):
            s.sendall(bytes.fromhex(x))
            data=s.recv(512)
            while len(data)<10 or len(data)<int.from_bytes(data[2:6],'big'):
                chunk=s.recv(512);assert chunk;data+=chunk
            assert data[6:10]==bytes(4),data.hex()
            return data
        send('80010000000c000001440000')
        if mod:
            send('80020000002d0000012a40000001000000094000000900000000000000000e01505a35000b0202004200000020')
            send('800200000041000001364000000101505a35000000094000000900000000000020'+sha(b'R33F'+mod).hex())
        data=send('8002000000230000014e4000000101505a350000000940000009000000000000200000')
        assert len(data)==53
        send('80010000000c000001450000')
        return data[16:48]
@contextlib.contextmanager
def attach(state):
    if state is None:
        yield
        return
    real=subprocess.Popen
    with wire(state,True) as s:
        def launch(args,**kw):
            kw['pass_fds']=(*kw.get('pass_fds',()),s.fileno())
            return real(args+['-chardev','socket,id=tp,fd='+str(s.fileno()),'-tpmdev','emulator,id=em,chardev=tp','-device','tpm-tis,tpmdev=em'],**kw)
        with patch.object(subprocess,'Popen',launch):yield
