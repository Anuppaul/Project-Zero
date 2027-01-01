"""QMP transport for actual PCIe primary removal. No guest memory writes."""
from lab43o import *
@contextmanager
def primary(m,depth=32,mirror_depth=32):
    proc=subprocess.Popen
    def port(args,**kw):
        if '-machine' in args:
            args=list(args)
            i=next(i for i,arg in enumerate(args) if arg.startswith('nvme,id=replacement,'))
            args[i]=args[i].replace('addr=b,','bus=primarybay,addr=00,')
            assert 'bus=primarybay' in args[i]
            ns=next(j for j,opt in enumerate(args) if opt.startswith('nvme-ns,bus=replacement,drive=release,'))
            boot=args[ns].split('bootindex=')[1]
            args[i]=args[i].replace('serial=PZ43G-LAB',f'serial=PZOP{m.eui:016X},drive=release,bootindex={boot}')
            del args[ns-1:ns+1]
            args[i-1:i-1]=['-global','ICH9-LPC.acpi-pci-hotplug-with-bridge-support=off',
                '-device','pcie-root-port,id=primarybay,addr=0b,chassis=11,slot=11,mem-reserve=2M']
        return proc(args,**kw)
    with patch.object(subprocess,'Popen',port),live(m,depth=depth,mirror_depth=mirror_depth) as x:yield x

def members(x):
    return next(v for v in x.g.qmp('query-pci')[0]['devices'] if v['slot']==11)['pci_bridge'].get('devices',[])

def insert(m,x,drive,identifier='returned',depth=24):
    retained=drive==m.disk and any(v.get('device')=='release' for v in x.g.qmp('query-block'))
    if not retained:x.g.qmp('blockdev-add',driver='raw',file=dict(driver='file',filename=str(drive)),**{'node-name':identifier+'blk'})
    x.g.qmp('device_add',driver='nvme',bus='primarybay',addr='00',serial=f'PZOP{m.eui:016X}',
            drive='release' if retained else identifier+'blk',id=identifier,max_ioqpairs=depth)
    assert [dev['qdev_id'] for dev in members(x)]==[identifier]
