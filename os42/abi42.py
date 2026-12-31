"""Fixed lab layout shared by the literal guest components and external tools."""
import sys,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os41'))
import display41 as display
from display41 import gpu,net,f,w,z,d,patch,market
from registry_abi import q,NV,PENDING,CAT,REG,private
import anchor
from contextlib import contextmanager
M=private(1)
B=gpu.LIMIT
TABLES=B+4096
BANK=0x180000
OUT=B+0x8000
LIMIT=OUT+BANK
END=LIMIT+0x2b0000
LBA=100016
STEP=4096
TAG=b'PZOSB042'
CLAIM=b'PZLAB042'+struct.pack('<Q',131071)+bytes(496)
READ=anchor.READ.replace(bytes.fromhex('01505a35'),bytes.fromhex('01505a42'))
EXTEND=anchor.EXTEND.replace(bytes.fromhex('01505a35'),bytes.fromhex('01505a42'))
# B +0 candidate valid, +4 requested app, +8 catalog generation, +16 stage,
# +20 file bytes, +24 generation, +28 active bank, +32 previous anchor,
# +64 candidate digest, +96 next anchor, +128 preview hash, +160 verification.
# B +512 device bounce buffer. +4096 six PTs. +32768 build scratch.
