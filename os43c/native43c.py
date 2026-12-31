"""R43-C direct bytes for the QEMU pc/PIIX4 release and archive ATA targets."""
import sys
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os43'))
import native43 as prior
from abi42 import B,d
DIAG=B+0x600
HZ=3579545
BUDGET=8*HZ
legacy=prior.image
pio=prior.device42.emit

def clock(a,slave):
    # One probe per device selection, under the boot or joined DBES owner.
    # Record at +600 in the private build page. Never touch PCI data ports
    # on output. Save and restore CF8 with local interrupts masked.
    h,j=a.h,a.r
    h('4d8d9f'+d(DIAG)+' 41c70341544143 41c74304'+d(int(slave)))
    h('31c0 49894308 49894310 49894318 49894320 41c7432001000000')
    h('9c fa 66baf80c ed 4189c1')
    for reg,check in ((0,'3d86801371'),(0x80,'a801'),(0x40,'25feffffff 3d00b00000')):
        h('b8'+d(0x80000b00+reg)+' 66baf80c ef 66bafc0c ed '+check)
        j('0f84' if reg==0x80 else '0f85','disk42_restore')
    h('41c7432408b00000 41c7432000000000')
    a.l('disk42_restore')
    h('4489c8 66baf80c ef 9d 41837b2000')
    j('0f85','disk42_bad')

def wait(a):
    # R15 owns the handoff, R8D requests DRQ (8) or completion (0).
    # Caller PC identifies the wait site. The boot stack also retains
    # the return from disk42_complete to the controller barrier.
    h,L,j=a.h,a.l,a.r
    def branch(cc,name):j('0f'+cc,'disk42_'+name)
    h('4d8d9f'+d(DIAG)+' 488b0424 49894308 45894314')
    h('31c0 49894318 41894320')
    h('66ba08b0 ed 25ffffff00 4189c1 4531d2 31c9 66baf603')
    L('disk42_poll')
    h('ec')  # alternate status, no IRQ acknowledgement
    h('0fb6c0 41894310 3cff')
    branch('84','io_error')
    h('84c0');branch('84','io_error')
    h('a880');branch('85','again')
    h('a821');branch('85','io_error')
    h('2448 3440 4438c0');branch('84','ok')
    L('disk42_again')
    h('f390 ffc1 84c9');branch('85','poll')
    # Accumulate modular deltas, not an absolute comparison across rollover.
    # Repeated equal samples have their own bounded failure path.
    h('66ba08b0 ed 25ffffff00 66baf603 4439c8')
    branch('84','stalled')
    branch('83','delta')
    h('41ff431c')
    L('disk42_delta')
    h('4189c2 4429c8 4589d1 4531d2 25ffffff00 41014318')
    h('41817b18'+d(BUDGET));branch('82','poll')
    L('disk42_timeout')
    h('41c7432003000000');j('e9','disk42_bad')
    L('disk42_stalled')
    h('41ffc2 4181fa00400000');branch('82','poll')
    h('41c7432004000000');j('e9','disk42_bad')
    L('disk42_io_error')
    h('41c7432002000000')

def device(a,slave):
    # Preserve the R42 command path and both R43 role claims. Only the
    # probe prefix and the region [wait,bad) change, before relocation.
    class Port:
        raw=a.raw
        replacing=False
        def l(self,label):
            if label=='disk42_bad':self.replacing=False
            if self.replacing:return
            a.l(label)
            if label=='disk42_probe':clock(a,slave)
            if label=='disk42_wait':
                wait(a)
                self.replacing=True
        def h(self,s):
            if not self.replacing:a.h(s)
        def r(self,op,target):
            if not self.replacing:a.r(op,target)
    pio(Port())

def image(mod,cfg,key,pair,locked=False):
    if locked:return legacy(mod,cfg,key,pair,True)
    def role(a):
        # R43 installs the matching claim while emitting each target.
        slave=prior.device42.CLAIM==prior.claim(pair,True)
        assert prior.device42.CLAIM==prior.claim(pair,slave)
        device(a,slave)
    with patch.object(prior.device42,'emit',role):
        data,l=legacy(mod,cfg,key,pair)
    assert l['db_plan']-l['disk42_probe']==4096
    for name in ('disk42_','copy43_'):
        assert l[name+'wait']<l[name+'timeout']<l[name+'bad']<l[name+'claim']
    return data,l
