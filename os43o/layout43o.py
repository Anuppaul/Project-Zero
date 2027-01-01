"""R43-O private and shared memory offsets for the locked storage profile."""
from native43j import D,abi,MM
from contextlib import contextmanager
from unittest.mock import patch
import bootstrap42
# Grow only the private RW/NX supervisor reservation. The signed bank,
# user roots, image file format and storage geometry are unchanged.
ARENA=abi.LIMIT+0x100000
IMAGE_END=ARENA+0x2b0000
@contextmanager
def profile_memory():
    with patch.object(abi,'LIMIT',ARENA),patch.object(abi,'END',IMAGE_END), \
         patch.object(bootstrap42,'LIMIT',ARENA),patch.object(bootstrap42,'END',IMAGE_END):
        yield

STRAND=0x7c000
STEP=0xc000
QUEUE_BYTES=0x2000
# Reserve space for both admin rings and mappings before assigning slots.
SLOTS=(ARENA-D-STRAND+STEP-2*0x7000)//(STEP+2*QUEUE_BYTES)
CONTROLLERS=(D+STRAND+(SLOTS-1)*STEP,ARENA-(0x7000+SLOTS*QUEUE_BYTES))
assert CONTROLLERS[0]+0x7000+SLOTS*QUEUE_BYTES<=CONTROLLERS[1] and 8<SLOTS<=32
REGIONS=(MM,MM+0x200000)
BUF,CHECK,BLOCK=D+0x6000,D+0x7000,D+0x8000
CTX,CURRENT,BIT,ONLINE,DOCK,BAR,PORT,HELD,MODE,GRANT,REBUILT,STEPS,SPARE,TOPO=(
    D+0x9000+i*8 for i in range(14))
TOKEN=D+0x9200
def delta(t):return 0 if not t else STRAND+(t-1)*STEP
def buffer(t):return BUF+delta(t)
PRIMARY_BAY,PBAR,PPORT,RETURNED,SWITCHES,EVENT,FAILURE,ELASTIC,BOUNDARY,SECOND_MAX,RESTORED,RETRIES=(
    D+0x9400+i*8 for i in range(12))
