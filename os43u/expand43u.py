"""Q35 hardware fixture for up to four extra, independently backed NVMe endpoints."""
from primary43u import *

def disks(m):return drives(m)[:2]

def drives(m):
    return tuple(m.path/(name+'.img') for name in ('extraA','extraB','extraC','extraD'))

def serial(m,index):
    return ('PZPA','PZPB','PZPC','PZPD')[index]+f'{m.eui:016X}'

@contextmanager
def expansion(m,attached=(),depth=40,mirror=64,paths=None):
    proc=subprocess.Popen
    def ports(args,**kw):
        if '-machine' in args:
            args=list(args)
            for idx,p in enumerate(drives(m) if paths is None else paths):
                args.extend(['-device',f'pcie-root-port,id=x{idx},addr={16+idx:x},chassis={16+idx},slot={16+idx},mem-reserve=2M'])
                if idx in attached:
                    args.extend(['-drive',f'file={p},id=ext{idx},if=none,format=raw',
                        '-device',f'nvme,id=added{idx},drive=ext{idx},bus=x{idx},addr=00,max_ioqpairs=64,serial={serial(m,idx)}'])
        return proc(args,**kw)
    with patch.object(subprocess,'Popen',ports),primary(m,depth,mirror) as x:
        yield x

def add(m,x,idx,pages,valid=True,occupied=False):
    p=drives(m)[idx]
    with p.open('xb') as f:
        f.truncate((pages+1)*4096)
        if occupied:
            f.seek(-1,2);f.write(b'X')
    x.g.qmp('blockdev-add',driver='raw',file=dict(driver='file',filename=str(p)),**{'node-name':f'ext{idx}'})
    x.g.qmp('device_add',driver='nvme',id=f'added{idx}',bus=f'x{idx}',addr='00',
            drive=f'ext{idx}',serial=serial(m,idx) if valid else 'foreign',max_ioqpairs=64)

def topology(x):
    items=[]
    for row in x.g.qmp('query-pci')[0]['devices']:
        if row['slot'] not in (16,17,18,19):continue
        for v in row['pci_bridge'].get('devices',[]):
            items.append((row['slot'],v['bus'],v['slot'],v['qdev_id'],v['regions'][0]['address']))
    return sorted(items)
