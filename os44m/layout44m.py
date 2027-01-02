"""Record offsets for interactive documents. All addresses refer to private NX pages."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os44h'))
from web44h import *
HERE=Path(__file__).resolve().parent
ACTIONS=0x4400
ACTION_N=0x1c0
FORM=0x1c4
FOCUS=0xf5000
VALUES=0xf6000
MAX_FIELDS=48
assert ACTIONS+MAX_FIELDS*64<=0x5000 and VALUES+MAX_FIELDS*64<0x100000
HANDLING=FOCUS+4
BACKUP=FOCUS+16

HANDLER_COUNT=FOCUS+0x330
DEPTH=HANDLER_COUNT+4
LISTENERS=0xf7000
HISTORY=0xfa000
assert LISTENERS+8*1024<=HISTORY and HISTORY+16+16*512<=0x100000

# Page-owned data beyond the 16-entry visit log. The second copy belongs
# to the handler transaction. All offsets are in the private NX workspace.
POOL=0x1b1000
SPAN_M=0x27000
UNDO=POOL+SPAN_M
SAVE_ALLOC=FOCUS+0xe00
SAVE_STR=SAVE_ALLOC+8
FRAMES=0xff000
ALLOC=DEPTH+8
JS_FRAME=DEPTH+28
LEVEL=DEPTH+16
SIGNATURE=0xff900
assert HISTORY+16+16*512<=POOL and FRAMES+8*256<=SIGNATURE<0x100000-128
OP_K=0xff980
START_K=0xff988

DOM_BUSY=DEPTH+40
STR_USED=DEPTH+48
STRINGS=LISTENERS+8*1024
assert STRINGS+4096<=HISTORY and STR_USED+4<VALUES

EVENT_FRAME=0xffa00
NODE=0xffb00
LOCAL_COUNT=NODE+8
CELLS=256
TAGS=POOL+CELLS*512
DEBT=TAGS+256
RUNS=DEBT+4
FREED=RUNS+4
DOC=FREED+4
OPEN=DOC+4
PARSED=OPEN+4
TREE_LINKS=TAGS+512
# Parent, first, last, previous, next and self. References are workspace offsets.
SCRATCH=TREE_LINKS+CELLS*32
assert UNDO+SPAN_M==0x1ff000 and UNDO-SCRATCH>=16384
