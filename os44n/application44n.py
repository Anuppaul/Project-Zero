"""Zero Browser v14. Reuse v8's TLS, HTTP, resource loader and viewport."""
from edges44n import compact
from layout44n import *
from controls44n import document
from application44h import dist,network as inherited,transport
from scroll44h import Web as Scroll
from events44n import events
from js44n import javascript,interpreter
from extent44n import ENTRY,packet,SPLIT
import resources44h,application44h

def resources(a):
    label=a.l
    def complete(n):
        label(n)
        # Keep comment positions and immutable source spans outside
        # layout bytes. Each entry is consumed once by the incremental tree.
        if n=='markup':a.h('4989f4')
        if n=='comment_done':
            a.h('8b85'+d(COMMENTS)+'3dff000000');a.r('0f83','omit_comment_n')
            a.h('ff85'+d(COMMENTS)+'c1e004 488d9405'+d(COMMENTS+16))
            a.h('48893a 498d442404 4829e8 894208 4889f1 4c29e1 83e904 894a0c')
            label('omit_comment_n')
        if n=="compose":
            a.h('48c785'+d(COMMENTS)+'00000000')
            # Drop leases on page replacement, including a transition to a
            # static page. Host probes own a separate anonymous workspace.
            a.h('48b8'+q(WORK)+'4839c5');a.r('0f85','empty_n')
            a.h('83bd'+d(CAPACITY)+'00');a.r('0f84','empty_n')
            a.h('53 31db 48bf'+q(base.VA+4096)+'488b4f10 488b17 6a2f58 cd80 5b 4885c0')
            a.r('0f85','failed');label('empty_n')
            a.h("31c0 8985"+d(ALLOC)+"8985"+d(STR_USED)+"488dbd"+d(TAGS)+"b900010000 f348ab")
        if n!='composed':return
        # Run document listeners once, after the last markup byte and before
        # initial layout. Keep the original source and end across each callback.
        h,j=a.h,a.r
        h('56 4156 4c8da5'+d(LISTENERS)+'448bad'+d(HANDLER_COUNT))
        h('4183fd08');j('0f87','failed')
        label('ready_next_j');h('4585ed');j('0f84','ready_done_j')
        h('41833c2404');j('0f85','ready_skip_j')
        h('498d742450 458b5c2408 4901f3 4154 4155');j('e8','js_entry');h('415d 415c')
        label('ready_skip_j');h('4981c400040000 41ffcd');j('e9','ready_next_j')
        label('ready_done_j');h('415e 5e')
    with patch.object(a,'l',complete),patch.object(resources44h,"javascript",javascript):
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

from history44n import history,hook

class Web(Scroll):
    extended_rx=True
    def h(self,s):
        if s=='c785140200000a000000' and 'net_draw' in self.labels and 'net_parse_fail' not in self.labels:
            self.r('e8','commit_j')
        super().h(s)

    def l(self,n):
        super().l(n)
        hook(self,n)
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
    with patch.object(application44h,'resources',resources),patch.object(application44h,'transport',scheduled_transport):
        inherited(a)
    events(a)
    history(a)

def program():
    with compact(),patch.object(old,'network',network),patch.object(old,'Web',Web),patch.object(old,'document',document):
        binary=old.program()
    ua=b'ZeroBrowser/8.0 (Project Zero, interoperability test)'
    updated=b'ZeroBrowser/14.0 (Project Zero interoperability test)'
    assert len(ua)==len(updated) and binary.count(ua)==1
    main=binary.replace(ua,updated)
    stub=bytes.fromhex('48b8'+q(ENTRY)+'ffe0')
    assert main.count(stub)==1 and len(main)<=SPLIT
    body=interpreter()
    reject=base.VA+0x4000+main.index(stub)+len(stub)
    return main.ljust(SPLIT,b'\xcc')+body+b'\xe9'+struct.pack('<i',reject-ENTRY-len(body)-5)

def message(ro=None):
    from extent44n import manifest
    raw=program()
    return dist.message(base.IDENT,14,24,2,raw[:SPLIT],old.prev.book() if ro is None else ro,manifest(packet(raw[SPLIT:])))
