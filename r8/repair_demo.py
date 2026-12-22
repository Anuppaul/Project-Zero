"""Deterministic bounded repair demonstration using a previously approved manifest."""
from pathlib import Path
import lab
doc=lab.read('todo.json')
trusted=lab.ROOT.joinpath('todo').read_bytes()
def exercise(label,blob):
    for attempt in (1,2):
        try:
            if blob!=lab.pack(lab.slots(doc)):raise ValueError('object differs from manifest')
            if lab.export(lab.CORE.read_bytes(),blob)!=trusted:raise ValueError('ELF mismatch')
            print(label,attempt,'verified',lab.sha(trusted))
            return
        except ValueError as err:
            print(label,attempt,'rejected',err)
            if attempt==2:raise
            blob,_=lab.restore(doc,blob)
original=lab.ROOT.joinpath('todo.pz8').read_bytes()
exercise('truncated',original[:-4])
exercise('wrong-label',original.replace(b'My tasks',b'My plans'))
exercise('bad-magic',b'XXXX'+original[4:])
