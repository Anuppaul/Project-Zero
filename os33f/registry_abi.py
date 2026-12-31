"""R33-F external byte placement constants. Only boot slots have static roots."""
import struct
N=16;ROOTS=0x375000;STEP=0x7000
C=ROOTS+2*STEP;J=C+0x1000;S=J+0x2000;REG=S+0x1000
A=0x373000;R=0x374000;TICK=0x134108;VA=0x8000000000;U=VA+0x1000
CAP=J+0x900;D=J+0xe00;MEM=J+0xf00
ARENA=1<<32;PTA=0x12e000
def d(x):return struct.pack('<I',x&0xffffffff).hex()
def q(x):return struct.pack('<Q',x&((1<<64)-1)).hex()
def record(i):return J+0x100+i*0x80
def private(i):return ROOTS+i*STEP+0x4000 if i<2 else ARENA+i*0x20000+0x4000
def cap(i):return CAP+i*64
def pool(i):return J+0x1000+(i-2)*0x80
PENDING=REG+0x100;CAT=REG+0x1000;TMP=CAT+8192
POL=CAT+512;ROWS=CAT+3072;WORK=TMP+8192;SEAL=WORK+0x13000
NV=SEAL+4096;TIS_PT=NV+4096;SIZE=TIS_PT+4096
CURRENT=NV+512;PAIR=NV+544;NEXT=NV+608;DIGEST=NV+640
BUF=0x196000;REQ=0x1a0000;OUT=REQ+256
