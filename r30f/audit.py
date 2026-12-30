"""Verify every catalog record and emit a reviewable inventory."""
import struct,hashlib,sys
from pathlib import Path
def audit(path,n):
    raw=path.read_bytes()
    magic,ver,count,size,res=struct.unpack_from('<8s4I',raw)
    start=24+56*n
    assert (magic,ver,count,size,res)==(b'PZCAT01\0',1,n,len(raw)-start,0)
    rows={}
    for off in range(24,start,56):
        i,v,length,align,kind,res,digest=struct.unpack_from('<6I32s',raw,off)
        assert i not in rows and v and length and align and align&(align-1)==0 and kind in (0,1) and not res
        data=raw[start:start+length];start+=length
        assert len(data)==length and hashlib.sha256(data).digest()==digest
        rows[i]=(v,length,align,['RX','R'][kind],digest.hex())
    assert start==len(raw)
    return rows
old=audit(Path('r30e/fixtures/navigation.pzc'),127)
new=audit(Path(sys.argv[1])/'responsive.pzc',130)
assert list(new.items())[:127]==list(old.items()) and list(new)[127:]==[222,223,224]
assert sum(row[3]=='RX' for row in new.values())==117
print('id version bytes alignment permission sha256')
for i,row in new.items():print(i,*row)
