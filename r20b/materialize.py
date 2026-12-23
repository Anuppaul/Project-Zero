"""External literal-byte placement. No instruction encoder, compiler or assembler."""
import hashlib,sys
from pathlib import Path
root=Path(__file__).resolve().parent
original=(root.parent/'r11/zero').read_bytes()
assert hashlib.sha256(original).hexdigest()=='487478f21716077710526275f7ccd982990edf805192fbb37fae6a2dda9a6c79'
b=bytearray(original)
def put(offset,raw):
    b[offset:offset+len(raw)]=raw
def wipe(start,end):
    put(start,bytes(end-start))
# SDK's existing payload validator: accept mode 0 only.
assert b[0x221:0x22c]==bytes.fromhex('41837F04010F87D4010000')
b[0x225]=0
# Embedded ELF template: keep the original libc entry and all relocation records.
put(0x11b0,original[0x11c0:0x1250])
wipe(0x1240,0x1270)
# Exact startup bytes at ELF virtual 0x400300: mode check, establish registers,
# jump to existing import resolver. No GTK symbol lookup.
wipe(0x1300,0x1400)
put(0x1300,bytes.fromhex('41BF00104000 41837F0400 0F85EF050000 BB00000002 E9E5000000'))
# Import resolver now falls through to CLI dispatch only.
wipe(0x1437,0x1480)
put(0x1437,bytes.fromhex('B880044000 FFE0'))
# Remove unreachable GTK bootstrap, callback code and names.
wipe(0x1500,0x1900)
wipe(0x1920,0x1a00)
wipe(0x1a20,0x1d10)
wipe(0x1d30,0x1e00)
put(0x1d10,b'PZ CLI: startup failure\n')
wipe(0x1e01,0x1e0f)
wipe(0x1e20,0x1e30)
# SDK contract is user-visible data; the existing write loop uses a fixed length.
contract=(root/'contract.txt').read_bytes()
assert len(contract)<0x900
wipe(0x3700,0x4000)
put(0x3700,contract)
# Only the immediate length of the existing write is updated.
put(0x20ad,len(contract).to_bytes(4,'little'))
sys.stdout.buffer.write(b)
