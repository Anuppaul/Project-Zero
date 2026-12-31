"""Literal x86-64 admission before sharing a timed-out PC ATA channel."""
from pathlib import Path
from unittest.mock import patch
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os43c'))
import native43c as base
from abi42 import d
import work43d as work

DIAG=base.DIAG
RETRIES=DIAG+40
clock=base.clock

def guarded(a,slave):
    # Both device probes share the controller and private diagnostic
    # record. Don't overwrite the original timeout or touch selection
    # while the previous command still owns the channel. Alternate
    # status does not acknowledge an IRQ.
    a.h('4183bf'+d(base.DIAG+32)+'03')
    a.r('0f82','disk42_admit')
    a.l('disk42_recheck')
    a.h('66baf603 ec 24e9 3c40')
    a.r('0f84','disk42_admit')
    a.h('41ff87'+d(RETRIES))
    a.r('e9','disk42_bad')
    a.l('disk42_admit')
    clock(a,slave)

def image(mod,cfg,key,pair,locked=False):
    if locked:
        with patch.object(work.block,'emit',lambda a:work.emit(a,True)):
            return base.image(mod,cfg,key,pair,True)
    with patch.object(base,'clock',guarded),patch.object(work.block,'emit',work.emit):
        data,l=base.image(mod,cfg,key,pair)
    for prefix in ('disk42_','copy43_'):
        assert l[prefix+'probe']<l[prefix+'recheck']<l[prefix+'admit']<l[prefix+'restore']
    return data,l
