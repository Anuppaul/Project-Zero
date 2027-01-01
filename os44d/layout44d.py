"""R44-D byte placement and offsets. All addresses inside the parser are context-relative."""
from pathlib import Path
import sys,struct
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os44c'))
import core44c as c
import app44c as app
from core44c import Bytes, U, base, d, q, patch, records
VA=base.VA
CTX=VA+0x30000
SOURCE=0x10000
BINARY=0x110040
SCAN=0x1d0000
LIST=0x2d0000
PIX=LIST+0x10000
CAP=0xa0000
SIZE=PIX+CAP
SNAP=VA+0x148000
# In the app, memory up to the next page table is contiguous with the first part.
PHYSICAL=c.PHYS+c.SURFACE_BYTES+0x4000
TABLE=PHYSICAL+SIZE
STAGED=TABLE+4096
FROZEN=STAGED+SIZE-LIST
END=FROZEN+SIZE-LIST
assert END<0x1800000 and SNAP-VA+SIZE-LIST<0x200000
