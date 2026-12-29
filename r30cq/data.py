"""External Unicode 15.1 data packing, not runtime logic."""
import gzip,struct
from pathlib import Path
H=Path(__file__).resolve().parent
CLASSES='L R AL EN ES ET AN CS NSM BN B S WS ON LRE LRO RLE RLO PDF LRI RLI FSI PDI'.split()
MISSING={'Left_To_Right':'L','Right_To_Left':'R','Arabic_Letter':'AL','European_Terminator':'ET'}
def lines(name):
    return gzip.decompress((H/'source'/(name+'.txt.gz')).read_bytes()).decode().splitlines()
def span(v):
    p=v.split('..');return int(p[0],16),int(p[-1],16)
def properties():
    p=[0]*0x110000
    for row in lines('DerivedBidiClass'):
        a,b=map(str.strip,row.removeprefix('# @missing:').split(';'));lo,hi=span(a)
        p[lo:hi+1]=[CLASSES.index(MISSING.get(b,b))]*(hi-lo+1)
    for row in lines('DerivedBinaryProperties'):
        a,b=map(str.strip,row.split(';'));assert b=='Bidi_Mirrored';lo,hi=span(a)
        for i in range(lo,hi+1):p[i]|=32
    for row in lines('BidiBrackets'):
        a,b,t=map(str.strip,row.split(';'));p[int(a,16)]|=(1 if t=='o' else 2)<<6 | (int(b,16)+1)<<8
    for row in lines('BidiMirroring'):
        if row.startswith('# @missing:'):continue
        a,b=map(str.strip,row.split(';'));p[int(a,16)]|=(int(b,16)+1)<<29
    return p
def asset():
    p=properties();r=[(i,v) for i,v in enumerate(p) if i==0 or v!=p[i-1]]
    return b'PZBD151\0'+struct.pack('<II',len(r),0)+b''.join(struct.pack('<IIQ',i,0,v) for i,v in r)
if __name__=='__main__':
    import sys
    b=asset();Path(sys.argv[1]).write_bytes(b);print(len(b),(len(b)-16)//16)
