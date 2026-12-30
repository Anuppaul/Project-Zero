"""External real legacy PC regression of the new native PCI emitter."""
import contextlib,struct
from tpm_probe import ROOT
import vm_release as vm
import pci_q35
k=vm.payload.k
old=k.discovery.emit
try:
    k.discovery.emit=pci_q35.emit
    raw,_=k.image()
finally:
    k.discovery.emit=old
vm.v.c.EFI=raw
vm.v.c.IMG=bytes(k.disk(raw))
with contextlib.closing(vm.v.Guest(256,initial=vm.PZFS,nic='absent')) as g:
    p,base,sections,bounds,*_=vm.v.ready(g)
    b=g.memory(p+0x192000,0x100)
    magic,count,matches,accepted,status,scans,ident,cls,cmd,hdr,timing,old,ide_count,init=struct.unpack_from('<8s13Q',b)
    assert (magic,matches,status,scans,ident,ide_count,init)==(b'PZDEV001',1,0,256,0x70108086,1,0)
    assert timing&0x80000000 and old==0
    vm.ac.loader(g,p,7,[1,1,1])
    vm.ac.sc.check(g,p,7,vm.ac.packages(),variant='default')
    vm.ac.service(g,p,7,'fault')
    vm.ac.check_screen(g,p,7,2)
    g.qmp('cont')
    g.qmp('quit');assert g.proc.wait(timeout=10)==0
    assert g.disk.read_bytes()==vm.PZFS
    print('PASS original PC/PIIX profile actual SDK readiness, existing IDE timing retained, no initializer write, work disk exact')
