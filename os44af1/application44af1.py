"""Zero Browser v37. Reuse v8's TLS, HTTP, resource loader and viewport."""
from edges44af1 import compact
from layout44af1 import *
from controls44af1 import document
from application44h import dist,network as inherited,transport
from scroll44h import Web as Scroll
from events44af1 import events
from js44af1 import javascript,interpreter
from extent44af1 import ENTRY,packet,SPLIT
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
            a.h('488dbd'+d(TASKS)+'31c0 b900120000 f348ab')
            a.h('48c785'+d(COMMENTS)+'00000000')
            # Drop leases on page replacement, including a transition to a
            # static page. Host probes own a separate anonymous workspace.
            a.h('48b8'+q(WORK)+'4839c5');a.r('0f85','empty_n')
            a.h('83bd'+d(CAPACITY)+'00');a.r('0f84','empty_n')
            a.h('53 31db 48bf'+q(base.VA+4096)+'488b4f10 488b17 6a2f58 cd80 5b 4885c0')
            a.r('0f85','failed');label('empty_n')
            a.h("31c0 8985"+d(ALLOC)+"8985"+d(STR_USED)+"488dbd"+d(TAGS)+"b900020000 f348ab")
            a.h('6aeb5e');a.r('e8','js_entry');a.h('85c0');a.r('0f84','full_ad')
            a.h('c3');label('full_ad')
        # These calls run the guest scheduler in the signed RX extension.
        # Attribute scan sees R12..RSI and R8 (validated source path).
        if n=='script_h':
            a.h('56 6aea5e');a.r('e8','js_entry');a.h('5e')
        if n=='run_h':
            a.h('4156 4989f0 6ae95e');a.r('e8','js_entry')
            a.h('415e 5e');a.r('e9','markup')
        if n=='composed':
            a.h('56 4156')
            label('graph_request4')
            a.h('6ae75e');a.r('e8','js_entry')
            a.h('85c0');a.r('0f84','graph_finish4')
            a.r('e8','subget');a.r('e9','graph_request4')
            label('graph_finish4')
            a.h('6ae85e');a.r('e8','js_entry');a.h('415e 5e')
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
        import reader44af1,stream44af1
        with patch.object(application44h,'reader',reader44af1.reader),patch.object(application44h,'framing',stream44af1.framing):
            transport(a)

from history44af1 import history,hook

class Web(Scroll):
    extended_rx=True
    def h(self,s):
        if s=='8985'+d(KIND)+'ff85'+d(resources44h.COUNT_H)+'83bd'+d(resources44h.COUNT_H)+'10':s=s[:-2]+'20'
        if s=='83f804' and 'process_record' in self.labels and 'page_loaded' not in self.labels:
            super().h('83f804');self.r('0f85','no_headers_s')
            self.h('50 53 4154 4155 4156 4157 6afb5e');self.r('e8','js_entry')
            self.h('415f415e415d415c5b58')
            Bytes.l(self,'no_headers_s')
        if s=='83f803' and 'process_record' in self.labels and 'page_loaded' not in self.labels:
            super().h(s)
            self.r('0f84','record_ready_r')
        if s=='8b85'+d(HEADLEN)+'4c8d8405'+d(HTTP)+'448b8d'+d(USED)+'4129c1':
            # Only API jobs can complete with zero bytes of content.
            super().h(s);self.r('0f85','body_size_aa')
            super().h('83bd'+d(KIND)+'03')
            Bytes.l(self,'body_size_aa')
            return
        if s.startswith('4b8d3c08 31c0 6a0859 f348ab') and 'subget' in self.labels:
            self.h('83bd'+d(KIND)+'04');self.r('0f85','ordinary_span_q')
            self.h('0fb685'+d(LANE)+'69c000000600 0385'+d(HEADLEN)+'4c8d8405'+d(API_BODY))
            Bytes.l(self,'ordinary_span_q')
        if s=='48bf'+q(previous.U)+'48ff4740 6a0158cd80' and 'read' in self.labels and 'chunk' not in self.labels:
            self.h('4883bd'+d(FETCH_SP)+'00');self.r('0f85','pause_q')
        if s=='c785140200000a000000' and 'net_draw' in self.labels and 'net_parse_fail' not in self.labels:
            self.r('e8','commit_j')
        super().h(s)

    def l(self,n):
        if n=='process_record':self.r('e9','upload_begin_t')
        super().l(n)
        hook(self,n)
        from attach44af1 import hook_upload
        hook_upload(self,n)
        if n=='page_loaded':
            self.h('6aed5e');self.r('e8','js_entry')
            self.h('85c0');self.r('0f84','final_ac')
            self.r('e8','target_end');self.h('85c0');self.r('0f85','failed')
            self.r('e8','transfer');self.r('e9','page_loaded')
            Bytes.l(self,'final_ac')
        if n=='transfer':
            self.h('53 4154 4155 4156 4157 6afc5e');self.r('e8','js_entry')
            self.h('415f415e415d415c5b')
        if n=='go_link':
            self.h('83bd2004000000');self.r('0f84','activate_i')
        if n=='input':
            self.h('83bdd003000000');self.r('0f84','normal_key_i')
            self.h('85c0');self.r('0f88','normal_key_i')
            self.h('48ba'+q(WORK+FOCUS)+'833a00');self.r('0f85','field_key_i')
            Bytes.l(self,'normal_key_i')
        if n in ('proxy_reply','process_record'):
            self.h('c785'+d(NET_STEP)+d(1 if n=='proxy_reply' else 2))
        if n=='idle':
            self.h('83bdd003000000');self.r('0f84','ordinary_idle_q')
            self.h('48ba'+q(WORK+PENDING)+'833a00');self.r('0f85','wake_q')
            Bytes.l(self,'ordinary_idle_q')
        if n=='fetch_next':
            self.r('e8','drop_lanes_r')
            self.h('48bf'+q(WORK+PENDING)+'c70700000000')
            self.h('48bf'+q(WORK+FOCUS)+'31c0 b900040000 f348ab')
        if n=='as_search':
            self.h('31c0 83bd'+d(MODE)+'00 0f94c0 8985'+d(FOCUS+8))
        if n=='compose':
            self.h('488dbd'+d(VARS)+'31c0 b960000000 f348ab')
        if n=='failed':
            self.h('c685'+d(FORM_S+384)+'00')
            self.h('4883bd'+d(FETCH_SP)+'00');self.r('0f85','fetch_error_q')
            self.h('83bd'+d(HANDLING)+'00');self.r('0f85','undo_i')
            self.h('c785'+d(HISTORY+8)+d(0))

def network(a):
    application44h.client(a)
    resources(a)
    # Publish the existing TLS record writer alongside the client entries.
    inner=Bytes();inner.l('origin_f');scheduled_transport(inner)
    buf=inner.finish()
    start=0
    for offset,label in sorted((inner.labels[n]-inner.labels['origin_f'],n) for n in ('start_tls','tls_step','response','protect')):
        a.raw.extend(buf[start:offset]);Bytes.l(a,label);start=offset
    a.raw.extend(buf[start:])
    from upload44af1 import upload
    upload(a)
    from pump44af1 import pump
    pump(a)
    events(a)
    history(a)
    from attach44af1 import attach
    attach(a)

def program():
    with compact(),patch.object(old,'network',network),patch.object(old,'Web',Web),patch.object(old,'document',document):
        binary=old.program()
    ua=b'ZeroBrowser/8.0 (Project Zero, interoperability test)'
    updated=b'ZeroBrowser/37.0 (Project Zero interoperability test)'
    assert len(ua)==len(updated) and binary.count(ua)==1
    main=binary.replace(ua,updated)
    stub=bytes.fromhex('48b8'+q(ENTRY)+'ffe0')
    assert main.count(stub)==1 and len(main)<=SPLIT,len(main)
    body=interpreter()
    reject=base.VA+0x4000+main.index(stub)+len(stub)
    from dbes44af1 import link
    tail=body+b'\xe9'+struct.pack('<i',reject-ENTRY-len(body)-5)
    return main.ljust(SPLIT,b'\xcc')+link(tail)

def message(ro=None):
    from extent44af1 import manifest
    raw=program()
    return dist.message(base.IDENT,37,24,2,raw[:SPLIT],old.prev.book() if ro is None else ro,manifest(packet(raw[SPLIT:])))
