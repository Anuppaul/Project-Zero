"""Zero Browser v9. Reuse v8's TLS, HTTP, resource loader and viewport."""
from layout44i import *
from controls44i import document
from application44h import dist,network as inherited,transport
from scroll44h import Web as Scroll
from events44i import events
from js44i import javascript
import resources44h,application44h

def resources(a):
    with patch.object(resources44h,"javascript",javascript):
        resources44h.resources(a)

def scheduled_transport(a):
    # R33-G cooperative yield. Preserve flags, accumulator and stack at the
    # boundary. Count public loop indices, independent of operand values.
    label=a.l
    def boundary(n):
        label(n)
        if n in ('nc_mul_word','root_nc_mul_word','leaf_nc_mul_word'):
            a.h('9c f7c50f000000 7507 50 6a0158cd80 58 9d')
        elif n=='ladder':
            a.h('9c 41f7c61f000000 7507 50 6a0158cd80 58 9d')
    with patch.object(a,'l',boundary):
        transport(a)

class Web(Scroll):
    def l(self,n):
        super().l(n)
        if n=='go_link':
            self.h('83bd2004000000');self.r('0f84','activate_i')
        if n=='input':
            self.h('83bdd003000000');self.r('0f84','normal_key_i')
            self.h('85c0');self.r('0f88','normal_key_i')
            self.h('48ba'+q(WORK+FOCUS)+'833a00');self.r('0f85','field_key_i')
            Bytes.l(self,'normal_key_i')
        if n=='fetch_next':
            self.h('48bf'+q(WORK+FOCUS)+'31c0 b900040000 f348ab')
        if n=='as_search':
            self.h('31c0 83bd'+d(MODE)+'00 0f94c0 8985'+d(FOCUS+8))
        if n=='compose':
            self.h('488dbd'+d(VARS)+'31c0 b960000000 f348ab')
        if n=='failed':
            self.h('83bd'+d(HANDLING)+'00');self.r('0f85','undo_i')

def network(a):
    with patch.object(resources44h,'javascript',javascript),patch.object(application44h,'transport',scheduled_transport):
        inherited(a)
    events(a)

def program():
    with patch.object(old,'network',network),patch.object(old,'Web',Web),patch.object(old,'document',document):
        return old.program()

def message(ro=None):
    return dist.message(base.IDENT,9,24,2,program(),old.prev.book() if ro is None else ro,bytes(4096))
