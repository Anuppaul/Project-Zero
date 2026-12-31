"""R33-B2 external byte layout constants. No host runtime orchestration."""
import struct
N=4;ROOTS=0x375000;STEP=0x7000
C=ROOTS+N*STEP;J=C+0x1000;S=J+0x1000;SIZE=S+0x1000
A=0x373000;R=0x374000;TICK=0x134108;VA=0x8000000000;U=VA+0x1000
CAP=J+0x400;D=J+0x600
def d(x):return struct.pack('<I',x&0xffffffff).hex()
def q(x):return struct.pack('<Q',x&((1<<64)-1)).hex()
def record(i):return J+0x100+i*0x80
def private(i):return ROOTS+i*STEP+0x4000
def cap(i):return CAP+i*64
def pool(i):return J+0x800+(i-2)*0x80
