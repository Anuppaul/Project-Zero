"""Versioned R36 consumers with a desktop event callback. Test keys are ephemeral."""
import resident37
import apps36 as prev
from apps36 import f,m,z,fixtures,patch,sys
from pathlib import Path
FILE=Path(__file__).with_name('public.json')
class Client(f.k.Bytes):
    def l(self,name):
        if name=='mount':
            # Even with a self-consistent app identity, manager operations
            # remain unavailable. Check stale and out-of-domain event requests.
            for op in range(0x3b,0x3f):
                self.h('6a%02x58cd80 4883f8f3 7402 0f0b'%op)
            self.h('48ffca 6a3f58cd80 4883f8f3 7402 0f0b 48ffc2')
            self.h('6a025b 6a3f58cd80 4883f8ea 7402 0f0b 31db')
        super().l(name)
    def r(self,op,label):
        super().r(op,label)
        if op=='e8' and label=='activate':
            self.h('8b9d18030000 6a3f58cd80')
def messages(keys):
    with patch.object(f.k,'Bytes',Client):
        return prev.messages(keys)
def packages():
    with patch.object(prev,'FILE',FILE),patch.object(f.k,'Bytes',Client):return prev.packages()
if __name__=='__main__':
    if '--create' in sys.argv:
        with patch.object(fixtures,'FILE',FILE),patch.object(fixtures,'messages',messages):fixtures.create()
    packages()
