"""R43-P private and shared memory offsets for the locked storage profile."""
from native43j import D,abi,MM
from contextlib import contextmanager
from unittest.mock import patch
import bootstrap42
# Grow only the private RW/NX supervisor reservation. The signed bank,
# user roots, image file format and storage geometry are unchanged.
ARENA=abi.LIMIT+0x40c000
IMAGE_END=ARENA+0x2b0000
@contextmanager
def profile_memory():
    # Use the seventh reserved table page, directly below OUT.
    original=bootstrap42.layer
    @contextmanager
    def layer():
        mem=bootstrap42.f.k.c.memory_code
        class Tables(bootstrap42.z.g.Layer):
            def h(self,s):
                if s=='498b4668 4883f804':s='498b4668 4883f807'
                self.a.h(s)
        def pages(a,size,g):return mem(Tables(a),size,g)
        with patch.object(bootstrap42.f.k.c,'memory_code',pages),original(), \
             patch.object(bootstrap42.f.registry_loader,'PT_END',abi.OUT):
            yield
    with patch.object(bootstrap42,'layer',layer),patch.object(abi,'LIMIT',ARENA),patch.object(abi,'END',IMAGE_END), \
         patch.object(bootstrap42,'LIMIT',ARENA),patch.object(bootstrap42,'END',IMAGE_END):
        yield

STRAND=0x7c000
STEP=0xc000
QUEUE_BYTES=0x2000
# Reserve space for four admin rings and mappings before assigning slots.
SLOTS=(ARENA-D-STRAND+STEP-4*0x7000)//(STEP+4*QUEUE_BYTES)
RINGS=0x7000+SLOTS*QUEUE_BYTES
CONTROLLERS=tuple(D+STRAND+(SLOTS-1)*STEP+i*RINGS for i in range(4))
assert CONTROLLERS[-1]+RINGS<=ARENA and 32<SLOTS<=64
REGIONS=tuple(MM+0x200000*i for i in range(4))
BUF,CHECK,BLOCK=D+0x6000,D+0x7000,D+0x8000
CTX,CURRENT,BIT,ONLINE,DOCK,BAR,PORT,HELD,MODE,GRANT,REBUILT,STEPS,SPARE,TOPO=(
    D+0x9000+i*8 for i in range(14))
TOKEN=D+0x9200
def delta(t):return 0 if not t else STRAND+(t-1)*STEP
def buffer(t):return BUF+delta(t)
PRIMARY_BAY,PBAR,PPORT,RETURNED,SWITCHES,EVENT,FAILURE,ELASTIC,BOUNDARY,SECOND_MAX,RESTORED,RETRIES=(
    D+0x9400+i*8 for i in range(12))

MANUAL,AUTOJOB,ATTEMPTS,AUTOOK,REJECTED,STARTUP,DISKS,EXTMAX,XUNIT,PREVLIMIT,PAGES=(
    D+0x9500+i*8 for i in range(11))
XPORT=(D+0x9600,D+0x9610)
XBAR=(D+0x9608,D+0x9618)
XHEADER=D+0x53000
