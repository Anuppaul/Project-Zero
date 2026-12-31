"""Cross-process replay from one persistent lab, with no retained signing key."""
from pathlib import Path
import subprocess,sys,tempfile,hashlib
if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable verification assertions')
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'pending'
        def run(action,fail=None):
            print('ACTION',action,'reject' if fail else 'execute',flush=True)
            args=[sys.executable,'-B',str(Path(__file__).with_name('media43g.py')),action,str(path)]
            if fail is None:subprocess.run(args,check=True)
            else:
                result=subprocess.run(args,capture_output=True)
                assert result.returncode and fail in result.stderr and not b'QMP' in result.stdout
        run('prepare')
        run('prepare',b'FileExistsError')
        archive=path/'rescue.img'
        with archive.open('r+b') as f:
            first=f.read(1)
            f.seek(0);f.write(b'X');f.flush()
            run('recover',b'changed recovery media')
            f.seek(0);f.write(first)
        disk=path/'release.img'
        assert disk.read_bytes()==bytes(67108864)
        run('recover')
        recovered=hashlib.sha256(disk.read_bytes()).digest()
        run('recover')
        run('boot')
        assert hashlib.sha256(disk.read_bytes()).digest()==recovered
        print('PASS independent processes, no overwrite, changed archive refused, repeat recovery and cold start')
