"""R36 trusted window authority. All guest operations are literal x86-64 bytes."""
from registry_abi import C,R,ROOTS,VA,U,d,q,cap
LIVE=0x419000
SNAP=LIVE+4096
STATE=SNAP+4096
from records import SIDE,FROZEN,END
from registry_abi import TICK
BACK=0x1b0000
VIDEO=0x1a6000
MAIL=0x1990b0
VIEW=VA+0x4000
PIX=VA+0x10000
# LIVE: focus, count, revision, dirty LTRB, bottom-to-top IDs, restart flag.
# STATE: flight, frames, pixels, retries, restarts, faults, vector, rejected,
# delivered, dropped, queued, cancel, last LTRB (+96), consecutive faults (+112), magic (+120), FIFO (+128).
def emit(a,burst=False):
    h,L,j=a.h,a.l,a.r
    def br(c,n):j('0f'+c,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def base():h('498daf'+d(LIVE))
    def row():h('4989c5 49c1e508 4901ed') # R13=window(EAX)
    def inc(k):h('49ff87'+d(STATE+k));br('84','panic')
    def zero(off):h('49c787'+d(off)+d(0))
    def ret(x):h('48c7c0'+d(x));go('pool_return')
    def cmp(off,n,cc,label):h('4983bf'+d(off)+f'{n:02x}');br(cc,label)
    def key(n,label):h('3d'+d(n));br('84',label)
    def require(cc):br(cc,'ui_invalid')
    def save():h('9c fa fc 53 55 4154 4155 4156')
    def restore():h('415e415d415c5d5b9d c3')
    L('gui_init');save();base()
    h('48b8'+b'PZSCN035'.hex()+'498987'+d(STATE+120))
    call('ui_full');go('ui_return')
    L('gui_input');save();base()
    h('418b87'+d(MAIL+24)+'83e0fb 83f801');br('85','ui_return')
    h('418b87'+d(MAIL+16));key(0x58,'ui_cycle');key(15,'ui_tab')
    cmp(R,5,'84','ui_return')
    h('837d0000');br('84','ui_return')
    h('498b8f'+d(STATE+80)+'83f910');br('83','ui_overflow')
    h('4189848f'+d(STATE+128));inc(80);go('ui_return')
    L('ui_overflow');inc(72);go('ui_return')
    L('ui_cycle');cmp(R,5,'85','ui_requested')
    # A physical operator may rearm a parked service after a fault burst.
    zero(STATE+112);h('49c787'+d(R)+d(3));go('ui_return')
    L('ui_requested');h('c7453001000000');call('ui_full');go('ui_return')
    L('ui_tab');h('8b4d04 83f902');br('82','ui_return')
    # Raise bottom window. Redraw both title bars and the raised footprint.
    h('8b4500');row();call('ui_outer')
    h('0fb64520 488d7521 488d7d20 8b4d04 ffc9 f3a4 8807')
    h('894500');row();call('ui_outer');call('ui_flush')
    L('ui_return');h('31c0');restore()
    L('ui_flush');zero(STATE+80);h('498dbf'+d(STATE+128)+'31c0 b908000000 f348ab c3')
    # Half-open screen rectangles. The live and snapshot boxes are independent.
    L('ui_full');h('31c0 31d2 b980020000 beE0010000');go('ui_dirty')
    L('ui_outer');h('418b4508 418b550c 418b4d10 418b7514 8d4c0806 8d743206');go('ui_dirty')
    # RDI points at an owned fill record. Clip against the client viewport.
    L('ui_patch')
    h('8b07 8b5704 8b4f08 8b770c 01c1 01d6')
    h('458b4510 4183e808 4439c1 410f47c8 458b4514 4183e820 4439c6 410f47f0')
    h('39c8');br('83','ui_clean');h('39f2');br('83','ui_clean')
    h('458b4508 4183c004 4401c0 4401c1 458b450c 4183c01c 4401c2 4401c6')
    L('ui_dirty');h('48ff4508');br('84','panic')
    h('837d1800');br('84','ui_first')
    h('3b4510 0f474510 3b5514 0f475514 3b4d18 0f424d18 3b751c 0f42751c')
    L('ui_first');h('894510 895514 894d18 89751c')
    L('ui_clean');h('c3')

    # Caller already passed active CPU, CR3, mask, slot and generation checks.
    L('ui_dispatch');base()
    cmp(VIDEO+8,1,'85','ui_offline')
    h('4983fc00');br('84','ui_server')
    h('4983fc02');br('82','ui_denied')
    h('4c89e0 48c1e005 41f78407'+d(C+72)+d(8));br('84','ui_denied')
    h('4489e0');row();h('48be'+q(U+256)+'498b4650')
    h('4883f832');br('82','ui_denied')
    key(0x32,'ui_open')
    h('498b5500 4885d2');br('84','ui_absent')
    h('493b5668');br('85','ui_denied')
    key(0x38,'ui_control');key(0x39,'ui_boundaries');key(0x3a,'ui_clock')
    key(0x33,'ui_paint');key(0x34,'ui_move');key(0x35,'ui_close')
    key(0x36,'ui_take');key(0x37,'ui_erase');go('ui_denied')
    L('ui_open');h('49837d0000');br('85','ui_exists')
    h('837d040e');br('83','ui_invalid')
    h('817e10ffffff00');require('87')
    L('ui_move')
    # Bounds before addition, including border, title and shadow.
    for off,lo,hi in [(0,0,634),(4,34,474),(8,144,634),(12,68,440)]:
        h('8b46'+f'{off:02x}'+'3d'+d(lo));require('82')
        h('3d'+d(hi));require('87')
    h('8b06 034608 3d7a020000');require('87')
    h('8b4604 03460c 3dda010000');require('87')
    h('49837d0000');br('84','ui_admit')
    h('56');call('ui_outer');h('5e');go('ui_geometry')
    L('ui_admit')
    h('498b4668 49894500 4589651c 8b4610 41894518 488b4614 49894520 8b461c 41894528')
    # New windows start at the bottom. Opening cannot steal another focus.
    h('8b4d04 85c9');br('85','ui_insert')
    h('44896500')
    L('ui_insert');h('488d7c0d20 56 488d77ff fd f3a4 fc 5e 44886520 ff4504')
    L('ui_geometry');h('498d7d08 48a5 48a5');call('ui_outer');go('ui_success')
    L('ui_clock');h('498b87'+d(TICK));go('pool_return')
    # ID135 on up to 84 private UTF-8 bytes, returning byte and scalar offsets.
    L('ui_boundaries')
    h('48bf'+q(U+296)+'8b77f4 83fe54');require('87')
    j('488d15','sdk_properties');h('b9'+d(15656)+'49b8'+q(U+0x300)+'41b955000000')
    call('sdk_breaks');go('pool_return')
    L('ui_control')
    h('8b4614 ffc8 83f807');require('87')
    for off,limit in ((8,400),(12,120),(24,100),(28,84)):
        h('817e'+f'{off:02x}'+d(limit));require('87')
    h('8b461c 394620');require('87');h('394624');require('87')
    h('837e0808');require('82');h('837e0c08');require('82')
    h('837e1405');br('82','ui_paint');br('85','ui_text')
    h('31c9')
    L('ui_bar');h('807c0e2864');require('87')
    h('ffc1 83f908');br('82','ui_bar');go('ui_paint')
    L('ui_text')
    h('837e0820');require('82');h('837e0c30');require('82')
    # Validate committed UTF-8 and both extended-grapheme boundaries before
    # touching the scene. Keep this temporary table off the client page.
    h('56 4881ecb0020000 488d7e28 8b761c')
    j('488d15','sdk_properties');h('b9'+d(15656)+'4989e0 41b955000000')
    call('sdk_breaks')
    h('488bb424b0020000 4885c0');br('8e','ui_bad_text')
    for n,off in [('caret','20'),('anchor','24')]:
        h('89c1 4889e7 8b56'+off)
        L('ui_seek_'+n);h('3917');br('84','ui_found_'+n)
        h('4883c708 ffc9');br('85','ui_seek_'+n);go('ui_bad_text')
        L('ui_found_'+n)
    h('4881c4b8020000');go('ui_paint')
    L('ui_bad_text');h('4881c4b8020000');go('ui_invalid')
    L('ui_paint')
    for off,lo,hi in [(0,0,639),(4,0,479),(8,1,640),(12,1,480),(16,0,0xffffff)]:
        h('8b46'+f'{off:02x}'+'3d'+d(lo));require('82')
        h('3d'+d(hi));require('87')
    L('ui_erase');h('498b4658 4883f808');require('83')
    h('486bc018 498d7c0530 56');call('ui_patch');h('5e')
    h('49837e5037');br('84','ui_remove_fill')
    h('c7471400000000 49837e5038');br('85','ui_legacy_fill')
    h('8b4614 894714 57 56 4c89e0 48c1e00a 498dbc07'+d(SIDE)+'498b4658 48c1e007 4801c7 b910000000 f348a5 5e 5f')
    L('ui_legacy_fill')
    h('57 48a5 48a5 a5 5f');call('ui_patch');go('ui_success')
    L('ui_remove_fill');h('31c0 48ab 48ab 48ab 4c89e7 48c1e70a 498dbc3f'+d(SIDE)+'498b5658 48c1e207 4801d7 b910000000 f348ab');go('ui_success')
    L('ui_close');call('ui_destroy');go('ui_success')
    L('ui_take')
    h('44396500');br('85','ui_denied')
    cmp(STATE+80,0,'84','ui_empty')
    h('498dbf'+d(STATE+128)+'8b07 488d7704 49ff8f'+d(STATE+80)+'418b8f'+d(STATE+80)+'f3a5 c70700000000')
    inc(64);go('pool_return')
    L('ui_success');ret(0)
    L('ui_denied');inc(56);ret(-13)
    L('ui_empty');ret(-11)
    L('ui_absent');ret(-2)
    L('ui_exists');ret(-17)
    L('ui_invalid');inc(56);ret(-22)
    L('ui_offline');ret(-19)

    # Compact z-order, clear the private surface and flush input on focus change.
    L('ui_destroy');call('ui_outer')
    # Stop a pending frame from publishing a retired owner's pixels.
    h('498b87'+d(STATE)+'498987'+d(STATE+88))
    h('488d7d20 8b4d04 4489e0 f2ae');br('85','panic')
    h('4889fe 48ffcf f3a4 c60700 ff4d04 4c89ef 31c0 b920000000 f348ab')
    h('4c89e0 48c1e00a 498dbc07'+d(SIDE)+'31c0 b980000000 f348ab')
    h('44396500');br('85','ui_destroyed')
    call('ui_flush');h('8b4d04 85c9');br('84','ui_focus_none')
    h('0fb6440d1f 894500');row();call('ui_outer');h('c3')
    L('ui_focus_none');h('894d00')
    L('ui_destroyed');h('c3')
    # Called at mp_finish, while no user roots are running.
    L('ui_gc');save();base();h('41bc02000000')
    L('ui_gc_next');h('4489e0');row();h('49837d0000');br('84','ui_gc_skip')
    h('4c89e0 48c1e006 498dbc07'+d(cap(0))+'48837f2001');br('85','ui_gc_drop')
    h('488b4710 49394500');br('84','ui_gc_skip')
    L('ui_gc_drop');call('ui_destroy')
    L('ui_gc_skip');h('41ffc4 4183fc10');br('82','ui_gc_next')
    restore()

    # Only the pinned compositor can acquire the immutable scene or present.
    L('ui_server');h('49837e5030');br('84','ui_acquire')
    h('49837e5031');br('85','ui_denied')
    cmp(STATE,1,'85','ui_denied')
    h('498b4658 493b87'+d(SNAP+8));br('85','ui_denied')
    zero(STATE)
    # Finish this immutable scene in order. Later submissions remain dirty.
    # Continuous repaint cannot starve presentation by changing the revision.
    cmp(STATE+88,0,'85','ui_retry')
    h('498db7'+d(SNAP+16)+'498dbf'+d(STATE+96)+'48a5 48a5')
    h('498d97'+d(SNAP)+'8b4210 8b4a18 29c1 448b421c 442b4214')
    h('4189c9 450fafc8 4d018f'+d(STATE+16))
    h('696a14000a0000 8d6c8500 498db42f'+d(BACK)+'498bbf'+d(VIDEO+24)+'4801ef')
    h('4189ca 41c1e202 41bb000a0000 4529d3')
    L('ui_span');h('51 f3a5 59 4c01de 4c01df 41ffc8');br('85','ui_span')
    h('0faef8');zero(STATE+112);inc(8);go('ui_success')
    L('ui_retry');zero(STATE+88);inc(24);call('ui_full');go('ui_empty')
    L('ui_acquire')
    cmp(STATE,0,'85','ui_denied')
    h('837d1800');br('84','ui_success')
    h('4889ee 498dbf'+d(SNAP)+'b900020000 f348a5')
    h('498db7'+d(SIDE)+'498dbf'+d(FROZEN)+'b900080000 f348a5')
    if burst:
        # Test-only workload asks the replacement worker to fault before
        # its first commit, exercising the real consecutive-failure limit.
        cmp(STATE+112,0,'84','ui_normal_snapshot')
        h('41c787'+d(SNAP+48)+d(1));L('ui_normal_snapshot')
    zero(LIVE+16);zero(LIVE+24);zero(LIVE+48)
    inc(0);h('488b4508');go('pool_return')

    # Slot zero has an immutable boot image. Restart in place at a join,
    # with no live user roots and no service ticket. Preserve the scene.
    L('ui_recover');save()
    cmp(R,3,'82','ui_stable');cmp(R,5,'84','ui_stable')
    cmp(R,4,'85','ui_reset')
    inc(40);h('498b87'+d(R+48)+'498987'+d(STATE+48))
    inc(112);cmp(STATE+112,3,'82','ui_reset')
    # Two failed retries without a commit. Park only the service and blank
    # the CPU buffer and display. No input is delivered to invisible clients.
    h('49c787'+d(R)+d(5));zero(STATE);zero(STATE+88);call('ui_flush')
    h('498dbf'+d(BACK)+'31c0 b9'+d(1228800//8)+'f348ab')
    cmp(VIDEO+8,1,'85','ui_stable');call('display_present');go('ui_stable')
    L('ui_reset');inc(32);zero(STATE);zero(STATE+88);zero(LIVE+48)
    for off,n in [(ROOTS+0x4000,8192),(R+80,176),(0x415000,512),(BACK,1228800)]:
        h('498dbf'+d(off)+'31c0 b9'+d(n//8)+'f348ab')
    h('6641c787'+d(0x415000)+'7f03 41c787'+d(0x415018)+d(0x1f80))
    for off,x in [(0xc8,VA),(0xd0,51),(0xd8,0x202),(0xe0,VA+0x4000),(0xe8,43),(0,1)]:
        h('48b8'+q(x)+'498987'+d(R+off))
    base();call('ui_full')
    L('ui_stable');restore()
