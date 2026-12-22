"""Derive the reusable static board template from the reviewed direct image."""
import lab
from pathlib import Path
raw=lab.ROOT.joinpath('todo').read_bytes()
rows=lab.slots(lab.read('todo.json'))
for pos,value in rows:
    if raw[pos:pos+len(value)]!=value:raise ValueError(pos)
core=lab.apply(raw,[(off,bytes(len(b))) for off,b in rows])
if lab.sha(core)!=lab.CORE_HASH:raise ValueError('base mismatch')
if lab.export(core,lab.pack(rows))!=raw:raise ValueError('export mismatch')
lab.sys.stdout.buffer.write(core)
