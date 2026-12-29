"""External packing of Unicode General_Category, no runtime logic."""
import gzip,struct
from pathlib import Path
H=Path(__file__).resolve().parent
def categories():
    p=bytearray(0x110000)
    for row in gzip.decompress((H/'source/DerivedGeneralCategory.txt.gz').read_bytes()).decode().splitlines():
        span,cat=map(str.strip,row.split(';'));a=span.split('..');lo,hi=int(a[0],16),int(a[-1],16)
        v=1 if cat[0]=='M' else 2 if cat[0] in 'LNPS' else 0
        p[lo:hi+1]=bytes([v])*(hi-lo+1)
    return p
def table():
    p=categories();return b''.join(struct.pack('<II',i,v) for i,v in enumerate(p) if i==0 or v!=p[i-1])
