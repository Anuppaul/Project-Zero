"""Literal x86-64 frame ownership, task mapping and page-granular heap resize.

The supervisor owns arena PT entries [32*i,32*i+30]. Slot 15 ends
at 510. The R31-C permanent mappings at 0 and 511 are never leased.
R12D = first arena index, R13 = supervisor VA, R14 = arena PTE address.
"""
from registry_abi import *

def emit(a,budget=434):
    h,L,j=a.h,a.l,a.r
    def br(cc,name='panic'):j('0f'+cc,name)
    def call(name):j('e8',name)
    def go(name):j('e9',name)
    def ok(name):call(name);h('4885c0');br('85')
    def args():h('498dbf'+d(0x23000)+'498db7'+d(PTA))
    def push():h('53 55 4154 4155 4156 fc')
    def pop():h('415e 415d 415c 5d 5b c3')
    def index():h('418d141c')
    def inc(off):h('49ff87'+d(MEM+off))
    def pa(n):h('418b86'+d(n*8)+'2500f0ffff')
    def publish(n,addr,flags):
        pa(n);h('48ba'+q(flags)+'4809d0 498985'+d(addr))
    # EAX slot -> physical root, both the dispatch and return path use this.
    L('frame_root');h('4883f810');br('83')
    h('83f802');br('83','frame_dynamic')
    h('4869c0'+d(STEP)+'498d8407'+d(ROOTS)+'c3')
    L('frame_dynamic');h('c1e008 418b8407'+d(PTA)+'2500f0ffff');br('84')
    h('c3')
    L('frame_context');h('83f802');br('82')
    h('83f810');br('83')
    h('4189c4 41c1e405 4f8db4e7'+d(PTA))
    h('49bd'+q(ARENA)+'48c1e011 4901c5 c3')
    # EDX index. Nonvolatile registers survive every operation.
    L('frame_alloc');h('81fa40000000');br('82')
    h('81faff010000');br('83')
    h('4981bf'+d(MEM)+d(budget));br('83','frame_refused')
    h('52 498dbf'+d(0x23000));call('phys_alloc');h('5a 4885c0');br('84','frame_refused')
    h('50 4889c1');args();ok('vm_map');inc(0);inc(8)
    h('498b87'+d(MEM)+'493b87'+d(MEM+24));br('86','frame_peak')
    h('498987'+d(MEM+24))
    L('frame_peak');h('58 c3')
    L('frame_refused');inc(32);h('31c0 c3')
    # The owning app root or user leaf must be detached first. Keep the
    # supervisor alias NX while restoring W for zeroing, then unmap and free.
    L('frame_free');h('81fa40000000');br('82')
    h('81faff010000');br('83')
    h('418b84d7'+d(PTA)+'2500f0ffff');br('84')
    h('50 52 b901000000');args();ok('vm_protect')
    h('488b1424 48bf'+q(ARENA)+'48c1e20c 4801d7 31c0 b900020000 f348ab')
    h('5a 31c9');args();ok('vm_unmap');h('5e 498dbf'+d(0x23000));ok('phys_free')
    h('4983bf'+d(MEM)+'00');br('84')
    h('49ff8f'+d(MEM));inc(16);h('c3')
    # Input EAX index. reg_admit has already authenticated WORK.
    L('frame_build');push();call('frame_context')
    h('4c89f7 31c0 b91f000000 f348af');br('85')
    h('418baf'+d(WORK+20)+'81c5ff0f0000 c1ed0c 83c508 31db')
    L('build_more');index();call('frame_alloc');h('4885c0');br('84','build_abort')
    h('ffc3 39eb');br('82','build_more')
    # Frames 0..3 contain the private tables, 4..5 private data and stack,
    # 6..7 constants and mutable segment, 8 onward the rounded text extent.
    h('498db7'+d(WORK+65792)+'498dbd00600000 b900040000 f348a5')
    h('498dbd00800000 4889fa 8d4df8 c1e109 48b8cccccccccccccccc f348ab')
    h('4889d7 498db7'+d(WORK+256)+'418b8f'+d(WORK+20)+'f3a4')
    h('bb06000000')
    L('build_seal');h('83fb07');br('84','build_next')
    index();args();h('31c9');ok('vm_protect')
    h('83fb08');br('82','build_next')
    h('418b04de 2500f0ffff 4883c805 498984dde02f0000')
    L('build_next');h('ffc3 39eb');br('82','build_seal')
    for n,addr,flags in [(4,0x3008,7),(5,0x3018,7),(6,0x30a0,5),(7,0x30a8,7)]:
        publish(n,addr,(1<<63)|flags)
    publish(3,0x2000,7);publish(2,0x1000,7)
    h('498b87'+d(0x123000)+'49894500')
    publish(1,8,7)
    h('31c0');pop()
    L('build_abort');h('85db');br('84','build_fail')
    h('ffcb');index();call('frame_free');go('build_abort')
    L('build_fail');h('48c7c0f4ffffff');pop()
    # Revoke the root before unsealing. Verify that its physical owner is
    # the scheduler's authenticated task and that no PCID survives.
    L('frame_drop');push();h('89c3');call('frame_context')
    h('c1e308');pa(0);h('493b841f'+d(R+8));br('85')
    h('0f20e0 a900000200');br('85')
    h('49c7450800000000 0f20d8 0f22d8 bb1f000000')
    L('drop_next');h('ffcb 49833cde00');br('84','drop_empty')
    index();call('frame_free')
    L('drop_empty');h('85db');br('85','drop_next')
    h('31c0');pop()
    # Authenticated INT80/2f. RBX is requested page count, never an address.
    # Switch to resident CR3 for all changes. No user slice runs mid-resize.
    L('heap_resize');push()
    h('498b6e58 4883fd07');br('87','heap_invalid')
    h('0f20d8 50 498d8700301200 0f22d8 4489e0');call('frame_context')
    h('bb18000000 83c518')
    L('heap_scan');h('83fb1f');br('83','heap_count')
    h('49833cde00');br('84','heap_count')
    h('ffc3');go('heap_scan')
    L('heap_count');h('39eb');br('87','heap_shrink')
    h('53')
    L('heap_grow');h('39eb');br('83','heap_commit')
    index();call('frame_alloc');h('4885c0');br('84','heap_oom')
    h('480fbae83f 4883c807 498984dd00300000 ffc3');go('heap_grow')
    L('heap_commit');h('5b 31c0');go('heap_done')
    L('heap_oom');h('5d 41b8f4ffffff');go('heap_reduce')
    L('heap_shrink');h('4531c0')
    L('heap_reduce');h('39eb');br('86','heap_reduced')
    h('ffcb 49c784dd0030000000000000 4150');index();call('frame_free');h('4158')
    go('heap_reduce')
    L('heap_reduced');h('4963c0')
    L('heap_done');inc(40);h('5a 0f22da');pop()
    L('heap_invalid');h('48c7c0eaffffff');pop()
