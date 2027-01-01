"""Reuse the signed browser's private document arena for the HTTPS response."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os44f'))
from layout44f import *
from tls44f import *
HERE=Path(__file__).resolve().parent
HTTP=previous.SOURCE+0x10000-SCAN
BUDGET=-HTTP-64
assert BUDGET>1024*1024
# Keep accounting separate from the retained prefix and TLS record scratch.
TOTAL,DECODED,FRAME,HEADLEN,LEFT,DIGITS,CLIPPED=0x1120,0x1128,0x1130,0x1134,0x1138,0x1140,0x1144
