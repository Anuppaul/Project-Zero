"""R33-C external byte layout constants. No host runtime orchestration."""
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
REG=SIZE;ACTIVE=(REG+0x1000,REG+0x3000);WORK=REG+0x5000;SEAL=REG+0x7000;SIZE=REG+0x8000
BODY=4608;MESSAGE=4128;SIG=256;BUF=0x196000;PENDING=REG+0x300
def registry(i):return REG+0x100+i*0x80
