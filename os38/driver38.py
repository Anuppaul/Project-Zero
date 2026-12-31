"""Attach literal R38 code to the R37 desktop image at dispatch and BSP rendezvous."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'os37'))
import resident37 as w
from resident37 import z,f,patch,d
import board,ui38
base=w.image
class Service(z.g.Layer):
    def l(self,label):
        self.a.l(label)
        if label=='mp_finish':self.a.r('e8','board_poll')
class Routes(w.Route):
    def l(self,n):
        super().l(n)
        if n=='desktop_file':
            self.a.h('83bdd800000000');self.a.r('0f85','peripheral_action')
def image(mod,mode=w.MODE,fault=False):
    core=z.g.emit
    old=w.authority
    def records(a):
        old(Routes(a))
        board.emit(a)
    with patch.object(z.records,'MAPPED',board.LIMIT),patch.object(z.scene,'END',board.END38), \
         patch.object(z.g,'emit',lambda a:core(Service(a))),patch.object(w,'authority',records),ui38.install(w):
        return base(mod,mode,fault)
