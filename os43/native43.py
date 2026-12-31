"""R43 direct-byte resident. A second ATA target precedes publication."""
import sys,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os42'))
import abi42 as abi,bootstrap42 as base,device42,link42
from abi42 import patch,d
def claim(pair,mirror):
    assert len(pair)==16 and any(pair)
    return ((b'PZCOPY43' if mirror else b'PZLIVE43')+struct.pack('<Q',131071)+pair).ljust(512,b'\0')

def image(mod,cfg,key,pair,locked=False):
    disk,transaction=device42.emit,link42.emit
    class Slave:
        # Same checked PIO routines with private symbols and ATA Device 1.
        def __init__(self,a):self.a=a;self.raw=a.raw
        def h(self,s):
            self.a.h({'b0a0 ee':'b0b0 ee','b0e0 ee':'b0f0 ee'}.get(s,s))
        def l(self,label):self.a.l(label.replace('disk42_','copy43_'))
        def r(self,op,label):self.a.r(op,label.replace('disk42_','copy43_'))
    def devices(a):
        with patch.object(device42,'CLAIM',claim(pair,False)):disk(a)
        with patch.object(device42,'CLAIM',claim(pair,True)):disk(Slave(a))
        if not locked:
            # OVMF's pc IDE path can acknowledge FlushBlocks without a
            # device barrier. Once Zero owns the controller, revalidate
            # the primary and force ATA FLUSH CACHE before mounting work.
            site,=[i for i,(_,k) in enumerate(a.fix) if k=='fs_mount']
            off,_=a.fix[site]
            assert a.raw[off-1]==0xe8
            a.fix[site]=(off,'boot43_sync')
            a.l('boot43_sync')
            a.h('9c fa 53 56 57 4154 4155 4156')
            a.r('e8','disk42_probe');a.h('85c0');a.r('0f85','boot43_done')
            a.l('boot43_flush');a.h('66baf701 b0e7 ee')
            a.r('e8','disk42_complete')
            a.l('boot43_done');a.h('415e 415d 415c 5f 5e 5b 9d 85c0')
            a.r('0f84','fs_mount')
            a.h('48c7c0fbffffff c3')
    class Join:
        def __init__(self,a):self.a=a;self.raw=a.raw;self.r=a.r
        def l(self,name):
            self.a.l(name)
            if locked and name=='db_request':self.a.r('e9','ui_denied')
        def h(self,s):
            self.a.h(s)
            if s!='c785'+d(16)+d(9):return
            a=self.a
            def checked(label):
                a.r('e8',label);a.h('85c0');a.r('0f85','db_refuse')
            a.l('mirror_begin')
            checked('copy43_probe')
            for op,name in [(1,'mirror_write'),(2,'mirror_compare')]:
                a.l(name)
                a.h('8b451c 83f001 ba'+d(op));checked('copy43_bank')
            a.l('mirror_durable')
            checked('disk42_probe')
            a.l('primary_write')
    def resident(a):
        transaction(Join(a))
    # A separately signed Q35 profile accepts the one observed 32-port
    # window at 0x6000, only on the Q35 host bridge. Keep all checks
    # for unique RTL8029, class, I/O decode, BAR type, alignment and PROM.
    nic=abi.f.k.netdev.emit
    class Network:
        def __init__(self,a):
            self.a=a;self.l=a.l;self.r=a.r
        def h(self,s):
            if s=='83e0e0 3d00c00000':
                self.a.h('4181bf'+d(0x192104)+d(0x29c08086))
                self.a.r('0f85','net_bad_pci')
                s='83e0e0 3d00600000'
            if s=='3de0ef0000':s='3d00600000'
            self.a.h(s)
    with patch.object(device42,'emit',devices),patch.object(link42,'emit',resident):
        if locked:
            sys.path.append(str(ROOT/'os31o'))
            import pci_q35
            with patch.object(abi.f.k.discovery,'emit',pci_q35.emit),patch.object(abi.f.k.netdev,'emit',lambda a:nic(Network(a))):
                img,l=base.image(mod,cfg,key)
        else:img,l=base.image(mod,cfg,key)
    assert l['primary_write']>l['mirror_begin']
    assert l['db_plan']-l['disk42_probe']==4096
    assert all(img.count(claim(pair,b))==1 for b in [False,True])
    return img,l
