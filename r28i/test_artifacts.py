"""Independent ELF, byte-reconstruction, dependency and test-key oracle checks."""
import hashlib, pathlib, struct, sys
from test_native import O
R=pathlib.Path(__file__).resolve().parent
b=(R/'dbes-author-active').read_bytes()
assert b[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',b,16)==(2,62)
assert struct.unpack_from('<Q',b,24)[0]==0x401000
n=struct.unpack_from('<H',b,56)[0];assert n==7
ph=[struct.unpack_from('<IIQQQQQQ',b,64+56*i) for i in range(n)]
assert all(not (p[1]&3==3) for p in ph)
assert [p[1] for p in ph if p[0]==1]==[5,6]
assert [p[1] for p in ph if p[0]==0x6474e551]==[6]
interp=next(p for p in ph if p[0]==3);assert b[interp[2]:interp[2]+interp[5]]==b'/lib64/ld-linux-x86-64.so.2\0'
dyn=next(p for p in ph if p[0]==2);tags=[struct.unpack_from('<QQ',b,dyn[2]+i) for i in range(0,dyn[5],16)]
strtab=dict(tags)[5]-0x400000
assert [b[strtab+x:strtab+x+14] for t,x in tags if t==1]==[b'libsodium.so.23'[:14]]
assert b[strtab+1:].split(b'\0',1)[0]==b'libsodium.so.23' and dict(tags)[10]==57
assert O.ROOT_PUBKEY in b and bytes.fromhex('4d6a639f72645cfd8621cf9d0e7c980a0c922e10e14fe41bbb93ab05fc100327') not in b
for seed in (O.ROOT_SEED,*O.RELEASE_SEEDS.values()):
 assert seed not in b and hashlib.sha256(seed).digest() not in b
assert all(x in b for x in (O.KR_MAGIC,O.AN_MAGIC,O.STATE_MAGIC))
assert all(x not in b for x in (b'PZDBKR03',b'PZDBAN02',b'PZDBAC06'))
assert bytes.fromhex((R/'dbes-author-active.hex').read_text())==b
assert hashlib.sha256(b).hexdigest()=='0e3decd5c091cfe5e08f8b1a2551a6ffd99975b72b24df20ee1172edb42fd596'
print('Exact ELF/hex; RX and RW separated; non-executable stack; direct libsodium only; public lab root and distinct magic; no private test seeds embedded.')
