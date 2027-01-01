"""Cross-process recovery, integrity checks and an ordinary boot on one lab."""
from pathlib import Path
import subprocess,sys,tempfile,hashlib

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable verification assertions')
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)/'pending'
        def run(action,fail=None):
            print('ACTION',action,'reject' if fail else 'execute',flush=True)
            args=[sys.executable,'-B',str(Path(__file__).with_name('media43h.py')),action,str(root)]
            if action=='prepare':args+=['--sectors','524288']
            if fail is None:subprocess.run(args,check=True)
            else:
                result=subprocess.run(args,capture_output=True)
                assert result.returncode and fail in result.stderr and not b'QMP' in result.stdout
                print('REFUSED',fail.decode(),flush=True)
        run('prepare')
        run('prepare',b'FileExistsError')
        archive=root/'rescue.img'
        with archive.open('r+b') as f:
            first=f.read(1)
            f.seek(0);f.write(b'X');f.flush()
            run('recover',b'changed recovery media')
            f.seek(0);f.write(first)
        disk=root/'release.img'
        with disk.open('r+b') as f:
            f.truncate(524289*512)
            run('recover',b'incorrect replacement size')
            f.truncate(524288*512)
        print('INITIAL',digest(disk),flush=True)
        run('recover')
        recovered=digest(disk)
        run('recover')
        run('boot')
        assert digest(disk)==recovered
        print('PASS independent processes and stable replacement',recovered)
