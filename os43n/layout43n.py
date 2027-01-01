"""R43-N private and shared memory offsets for the locked storage profile."""
from native43j import D,abi,MM
STRAND=0x7c000
STEP=0xc000
QUEUE_BYTES=0x2000
# Reserve space for both admin rings and mappings before assigning slots.
SLOTS=(abi.LIMIT-D-STRAND+STEP-2*0x7000)//(STEP+2*QUEUE_BYTES)
CONTROLLERS=(D+STRAND+(SLOTS-1)*STEP,abi.LIMIT-(0x7000+SLOTS*QUEUE_BYTES))
assert CONTROLLERS[0]+0x7000+SLOTS*QUEUE_BYTES<=CONTROLLERS[1] and 8<SLOTS<=32
REGIONS=(MM,MM+0x200000)
BUF,CHECK,BLOCK=D+0x6000,D+0x7000,D+0x8000
CTX,CURRENT,BIT,ONLINE,DOCK,BAR,PORT,HELD,MODE,GRANT,REBUILT,STEPS,SPARE,TOPO=(
    D+0x9000+i*8 for i in range(14))
TOKEN=D+0x9200
def delta(t):return 0 if not t else STRAND+(t-1)*STEP
def buffer(t):return BUF+delta(t)
