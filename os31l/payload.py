"""Deterministically place the R31-L resident release via original native code."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'os31k'))
import layout as k
READY=b'Project Zero R31-L | resident ready | COM1 115200 8N1\r\n'
def image():
    prev=k.READY
    try:
        k.READY=READY
        return k.image()
    finally:k.READY=prev
if __name__=='__main__':
    out=Path(__file__).parent/'RESIDENT-L.EFI'
    b,_=image();out.write_bytes(b)
    print(len(b),out)
