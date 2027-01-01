"""Independent host processes. Filesystem decisions stay inside the guest."""
from pathlib import Path
import tempfile,sys,subprocess,hashlib

def test(folder):
    root=folder/'lab'
    def act(op,*args,refuse=None):
        print('ACTION',op,'deny' if refuse else 'run',flush=True)
        r=subprocess.run([sys.executable,'-B','-u',str(Path(__file__).with_name('media43i.py')),op,str(root),
                          *map(str,args)],capture_output=True)
        if refuse:
            assert r.returncode and refuse in r.stderr and not b'QMP' in r.stdout
            print('REFUSED',refuse.decode(),flush=True)
        else:
            print(r.stdout.decode(),end='',flush=True)
            if r.returncode:raise RuntimeError(r.stderr.decode()[-1500:])
    act('prepare','--sectors',262144)
    act('prepare',refuse=b'FileExistsError')
    act('format',0)
    act('grow',1,'--pages',8192)
    value=bytes(range(251))*553
    src=folder/'input'
    src.write_bytes(value)
    act('put',2,'--name','report.bin','--file',src)
    act('list',3)
    act('get',3,'--name','report.bin','--file',src,refuse=b'choose an unused')
    act('get',3,'--name','report.bin','--file',folder/'output')
    assert (folder/'output').read_bytes()==src.read_bytes()==value
    act('boot')
    print('PASS persistent commands',len(value),hashlib.sha256(value).hexdigest())
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:test(Path(td))
