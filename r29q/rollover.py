"""External public-lab policy encoder; native runtime uses literal bytes."""
import sys,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r29p"))
from anchor import A_PUB,A_BODY,A_N,make_anchor
from policy import ROOT_PUB,P_BODY,P_N,P_HEAD,P_SLOT,SLOTS,make,manifest,signer
EPOCHS=32
SEGMENT=8
def proposal(epoch,floor,ceiling,previous,slots,marker=None):
    b=bytearray(make(epoch,floor,ceiling,previous,slots)[:P_BODY])
    marker=int(epoch>1 and (epoch-1)%SEGMENT==0) if marker is None else marker
    struct.pack_into("<Q",b,72,marker)
    return bytes(b)+signer("root").sign(bytes(b))
