"""Observe what the firmware and R43-E do before changing the selector."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os43e'))
from lab43e import lab,platform,fixture,time,tempfile

def test(m):
    for name,blocks in [('both',[1,131071]),('primary',[1]),('backup',[131071]),('mbr-primary',[0,1])]:
        data=bytearray(m.original)
        for lba in blocks:data[lba*512:lba*512+512]=bytes(512)
        m.disk.write_bytes(data)
        with m.attach(),lab.vm(m.path,1,m.raw,secure=True) as g:
            deadline=time.monotonic()+70
            while not g.log.read_bytes() and b'PZREL:FAIL' not in lab.serial(m.path):
                assert time.monotonic()<deadline,lab.serial(m.path)[-280:]
                time.sleep(.05)
            print('BEFORE',name,lab.counters(g,'release'),lab.serial(m.path).split(b'PZREL:BEGIN')[-1][:180],flush=True)
        seen=m.disk.read_bytes()
        print('DISK',name,'same',seen==data,'restored',seen==m.original,flush=True)
        assert m.copy==m.archive.read_bytes() and lab.enroll(m.state)==m.anchor

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
