"""External deterministic layout of the two native Q35-compatible residents.
No Python inside the guest. No compiler or assembler. Secure Boot lab signing
is separate; these outputs are deliberately unsigned.
"""
from pathlib import Path
import sys,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os31l'))
import payload
import pci_q35

def images():
    k=payload.k
    old=k.discovery.emit
    try:
        k.discovery.emit=pci_q35.emit
        first,_=k.image()
        second,_=payload.image()
        return first,second
    finally:
        k.discovery.emit=old

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for name,image in zip(('RESIDENT-K-Q35.EFI','RESIDENT-L-Q35.EFI'),images()):
        (args.output/name).write_bytes(image)
        print(name,len(image),hashlib.sha256(image).hexdigest())
