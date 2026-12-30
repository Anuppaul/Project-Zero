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
old=audit(Path('r30f/fixtures/responsive.pzc'),130)
new=audit(Path(sys.argv[1])/'extended.pzc',152)
assert list(new.items())[:130]==list(old.items()) and list(new)[130:]==list(range(225,247))
assert sum(row[3]=='RX' for row in new.values())==138
print('id version bytes alignment permission sha256')
for i,row in new.items():print(i,*row)
for i in range(225,247):
    d=Path(sys.argv[1])
    raw=(d/f'{i}.bin').read_bytes()
    assert bytes.fromhex((d/f'{i}.hex').read_text())==raw
    assert new[i]==(1,len(raw),16,'R' if i==230 else 'RX',hashlib.sha256(raw).hexdigest())
for name in ('motion-window','paint','text-index','snapshot','net-query'):
    b=(d/name).read_bytes()
    assert b[:7]==bytes.fromhex('7f454c46020101') and b[18:20]==b'\x3e\0'
    off=struct.unpack_from('<Q',b,32)[0]
    size,count=struct.unpack_from('<HH',b,54)
    assert count>0
    for j in range(count):
        kind,flags=struct.unpack_from('<II',b,off+j*size)
        assert kind not in (2,3) and flags&3!=3
