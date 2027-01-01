"""New host process and cold QEMU boot for each persistent session."""
from pathlib import Path
import tempfile,sys,subprocess
def drill(folder):
    root=folder/'lab'
    def act(op,*args,deny=None):
        print('ACTION',op,flush=True)
        proc=subprocess.run([sys.executable,'-B','-u',str(Path(__file__).with_name('media43n.py')),
                             op,str(root),*map(str,args)],capture_output=True,stdin=subprocess.DEVNULL)
        log=proc.stdout.decode()
        if deny:
            assert proc.returncode and deny in proc.stderr and 'QMP' not in log
            print('REFUSED',deny.decode(),flush=True)
            return
        print(log,end='',flush=True)
        if proc.returncode:raise RuntimeError(proc.stderr.decode()[-1300:])
        return log
    act('prepare','--sectors',196613)
    act('prepare',deny=b'FileExistsError')
    screen=folder/'session.png'
    log=act('session','f9','v','n',*'test','ret','ret',*'saved','+ret','wait','--screen',screen)
    assert "b'File saved / committed'" in log and screen.read_bytes().startswith(b'\x89PNG')
    act('session','f9','--screen',screen,deny=b'FileExistsError')
    read=act('session','f9','v','bay-eject','bay-insert','j','ret','--bay')
    assert "b'Mirror rebuilt / verified'" in read
    cold=act('session','f9','v','ret','--replacement')
    assert "b'Verified / Enter saves window' b'saved'" in cold
    assert cold.split('ROOT ')[-1].strip()==read.split('ROOT ')[-1].strip()
    assert "b'Verified / Enter saves window' b'saved'" in read
    assert log.split('ROOT ')[-1].strip()==read.split('ROOT ')[-1].strip()
    print('PASS persistent private lab, restart in a fresh process and no overwrite')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:drill(Path(td))
