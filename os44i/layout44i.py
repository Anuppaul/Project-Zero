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
