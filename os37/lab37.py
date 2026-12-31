"""QEMU host harness. No writes to guest RAM or simulated program state."""
import resident37 as w
from apps36 import *
from programs37 import packages
from records import SIDE,FROZEN
from PIL import Image
from registry_abi import private
fixture=m.b.r.a.fixture
H=w.HERE
M=private(1)
WELCOME=b'Native desktop. '+bytes(range(32,127))+b'.'*81
assert len(WELCOME)==192
def desktop_media(disk):
    # One-time installation medium change after catalog provisioning. All
    # subsequent session boots use the exact previous drive without restaging.
    files=m.b.r.a.files(w.boot(w.MODE),(0,1))
    files.extend([(1,1,b'Documents',b''),(2,4,b'welcome',WELCOME),(2,1,b'agenda',b'focus')])
    drive=bytearray(disk)
    drive[16*512:38*512]=m.b.r.a.volume(files)[16*512:38*512]
    return bytes(drive)
@contextlib.contextmanager
def session(n,mod,raw,state,fault):
    efi,labels=w.image(mod,w.MODE,fault)
    v.c.EFI=efi;v.c.IMG=f.k.disk(efi);v.c.READY=v.READY
    print('session37',n,'fault',fault,len(efi),t.sha(efi),'input',t.sha(raw),flush=True)
    with m.attach(state),t.guest(n),contextlib.closing(v.Guest(256,False,initial=raw)) as g:
        magic,p,_,entry=struct.unpack('<8sQQQ',g.wait());assert magic==b'PZLIVE02'
        with patch.object(b,'SIZE',END):er,size,hs,sections=b.pe()
        base=entry-er
        assert p==base+sections['.data'][1]
        bounds=v.c.poll_bounds(base,sections)
        yield g,p,bounds
        for name in ('.text','.rdata'):
            vs,va,rs,ro,_=sections[name]
            assert g.memory(base+va,min(vs,rs))==efi[ro:ro+min(vs,rs)]
        t.memory(g,p,n,base,sections,size)
