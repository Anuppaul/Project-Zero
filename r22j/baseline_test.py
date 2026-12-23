"""Representative reference policy parity; baseline is not product code."""
from test import R,V0,V1,RAW,active,stage
import tempfile,pathlib,subprocess as sp,sys,fcntl,os
def run(d,o,p,rc):
    r=sp.run([sys.executable,R/'baseline.py',d,o,p],capture_output=True,timeout=5)
    assert(r.returncode,r.stdout,r.stderr)==(rc,b'',b''),(o,r.returncode)
with tempfile.TemporaryDirectory() as d:
    d=pathlib.Path(d);run(d,'u',V1,3);run(d,'i',V1,3)
    run(d,'i',V0,0);active(d,0);run(d,'i',V0,3);run(d,'u',V0,3)
    fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    run(d,'u',V1,2);os.close(fd)
    run(d,'u',V1,0);active(d,1);run(d,'u',V0,3);run(d,'r',V1,3)
    run(d,'r',V0,0);active(d,0);stage(d,None)
    bad=d/'bad';bad.write_bytes(RAW[1][:-1]);run(d,'u',bad,3);active(d,0)
print('Python reference: 3 valid lifecycle transitions, 8 rejected policy/lock/source cases, exact state parity')
