"""All guest data is in the existing private RW/NX arena."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os44g'))
from layout44g import *
HERE=Path(__file__).resolve().parent
KIND,FORMAT=0x10a0,0x10a4
RAW=0x20000
DEST=-0x100000
MAXSUB=DEST-HTTP-64
VARS=0xf0000
assert HTTP+MAXSUB+64==DEST
