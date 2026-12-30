"""External disposable data-volume fixture; regular files only."""
from pathlib import Path
import hashlib,struct,sys
N=4096;S=512
def pattern(m,b):return bytes((i*m+b)&255 for i in range(S))
def make():
    data=bytearray(N*S)
    data[:32]=b'PZBLK001'+struct.pack('<3Q',N,S,0x31415441445a50)
    data[S:2*S]=pattern(17,3);data[(N-1)*S:]=pattern(29,7)
    return bytes(data)
def expected_written(before=None):
    data=bytearray(make() if before is None else before)
    data[8*S:9*S]=pattern(13,0x51);data[9*S:10*S]=pattern(19,0xa7)
    return bytes(data)
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: fixture.py NEW_FILE')
    with Path(sys.argv[1]).open('xb') as f:f.write(make())
    print(len(make()),hashlib.sha256(make()).hexdigest())
