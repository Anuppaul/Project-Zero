"""Direct PCI configuration and native slot control for the Q35 mirror bay."""
from layout43u import *
from native43j import d,q
BRIDGE=0x80006000
ENDPOINT=0x80010000
def emit(a):
    port(a,1)
    port(a,0)
    port(a,2)
    port(a,3)
    port(a,4)
    port(a,5)

def port(a,index):
    # Optional matched data disks use separate bridge windows after
    # the boot controller's managed bridge. Never probe arbitrary buses.
    def name(k):return k.replace('n_',('o_','n_','pa_','pb_','pc_','pd_')[index],1)
    def L(k):a.l(name(k))
    def r(op,k):a.r(op,name(k))
    h=a.h
    bus=max(1,index)
    ENDPOINT=0x80000000+(bus<<16)
    bridge=(0x80005800,BRIDGE,0x80008000,0x80008800,0x80009000,0x80009800)[index]
    slot,window=(PORT,BAR) if index else (PPORT,PBAR)

    if index>=2:slot,window=XPORT[index-2],XBAR[index-2]
    def br(cc,k='n_invalid'):r('0f'+cc,k)
    def rd(at):
        h('b8'+d(at));r('e8','n_cfg')
    def wr(at,word):
        h('b8'+d(at)+'baf80c0000 ef 83c204 b8'+d(word)+'ef')
    L('n_cfg');h('baf80c0000 ef 83c204 ed c3')
    L('n_invalid');h('6afb58 c3')
    L('n_dock')
    rd(bridge);h('3d361b0c00');br('85')
    rd(bridge+0x18);h('25ffffff00 3d'+d(bus*0x10100));br('85')
    # Use the firmware-assigned, non-prefetchable bridge window. A newly
    # attached endpoint has no BAR allocation from a running firmware.
    rd(bridge+0x20);h('89c1 25f0ff0000 c1e010 85c0');br('84')
    h('81e10000f0ff 39c8');br('87')
    if index>=2:
        # Reject overlaps before touching an expansion BAR.
        for other in [PBAR,*XBAR[:index-2]]:
            h('413b87'+d(other));br('84')
    h('418987'+d(window))
    rd(bridge+0x34);h('25fc000000 b930000000')
    L('n_caps');h('83f840');br('82')
    h('3de4000000');br('87')
    h('0d'+d(bridge)+'89c3');r('e8','n_cfg')
    h('3c10');br('84','n_pcie')
    h('c1e808 25fc000000 ffc9');br('85','n_caps');r('e9','n_invalid')
    L('n_pcie');h('a900000001');br('84')
    h('83c318 41899f'+d(slot))
    L('n_power_on')
    h('418b87'+d(slot));r('e8','n_cfg')
    # Consume insertion attention and presence change once. Clear only
    # these W1C flags, leaving unrelated PCIe state intact.
    h('80e4f8 80cc01 25ffff0900 ef')
    rd(ENDPOINT);h('83f8ff');br('84','n_missing')
    h('3d361b1000');br('85')
    rd(ENDPOINT+8);h('c1e808 3d02080100');br('85')
    rd(ENDPOINT+16);h('83e00f 83f804');br('85')
    rd(ENDPOINT+4);h('6683e0f9 66ef')
    # Size BAR0 with decoding disabled. The profile supports 16 KiB.
    wr(ENDPOINT+16,0xffffffff)
    rd(ENDPOINT+16);h('25f0ffffff 3d00c0ffff');br('85')
    h('418b87'+d(window)+'ef 498987'+d(CONTROLLERS[index]+32))
    wr(ENDPOINT+20,0)
    rd(ENDPOINT+16);h('83e0f0 413b87'+d(window));br('85')
    rd(ENDPOINT+4);h('6683c806 66ef')
    rd(ENDPOINT+4);h('83e006 83f806');br('85')
    h('31c0 c3')
    L('n_missing');h('6a0158 c3')
    L('n_off')
    # Called only after all workers have drained. Stop the controller
    # before revoking bus mastering, then acknowledge removal via PCIe.
    rd(ENDPOINT);h('83f8ff');br('84','n_power_off')
    h('3d361b1000');br('85')
    rd(ENDPOINT+4);h('a802');br('84','n_revoke')
    rd(ENDPOINT+16);h('83e0f0 413b87'+d(window));br('85','n_revoke')
    h('4983bf'+d(0x12d408+8*index)+'00');br('84','n_revoke')
    h('49bc'+q(REGIONS[index])+'41c744241400000000 b900001000')
    L('n_wait_off');h('41f744241c01000000');br('84','n_revoke')
    h('f390 ffc9');br('85','n_wait_off');r('e9','n_invalid')
    L('n_revoke')
    rd(ENDPOINT+4);h('6683e0f9 66ef')
    L('n_power_off')
    h('49c787'+d(0x12d408+8*index)+d(0)+'0f20d8 0f22d8')
    h('418b87'+d(slot));r('e8','n_cfg')
    h('80cc07 66ef 31c0 c3')
