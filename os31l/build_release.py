"""External byte/PE/disk placement, independent media validation and hashes."""
from pathlib import Path
import sys,gzip,hashlib,argparse
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
import payload
from build import Bytes,align
import manager,release
from release_media import make
from release_oracle import audit_esp
NAMES=('deployment','install','update','rollback')
def artifact(mode,debug=False):
    k=(ROOT/'os31k/BOOTX64.EFI').read_bytes()
    l,_=payload.image()
    a=Bytes()
    manager.emit(a,mode,debug_trace=debug)
    release.emit(a,(len(k),len(l)))
    ro=align(0x1000+len(a.raw),4096)
    a.labels['rel_v1']=ro
    a.labels['rel_v2']=ro+0x200000
    b=manager.pack(a,k.ljust(0x200000,b'\0')+l.ljust(0x200000,b'\0'))
    return b,a.labels
def build(out):
    out.mkdir(parents=True,exist_ok=True)
    l,_=payload.image();(out/'RESIDENT-L.EFI').write_bytes(l)
    for mode,name in enumerate(NAMES):
        efi,_=artifact(mode)
        disk=make(efi,deployment=mode==0)
        audit_esp(disk,efi,deployment=mode==0)
        (out/(name+'.efi')).write_bytes(efi)
        with (out/(name+'.img.gz')).open('wb') as f:
            with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as g:g.write(disk)
        print(name,'EFI',len(efi),hashlib.sha256(efi).hexdigest(),'disk',hashlib.sha256(disk).hexdigest())
if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('out',type=Path,nargs='?',default=HERE)
    build(arg.parse_args().out)
