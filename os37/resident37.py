"""R37 resident layout. Extend the pinned manager and compositor in the R36 image."""
import sys,struct
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os36'))
import gui36 as z
from registry_abi import *
from scene36 import STATE,LIVE
from records import SIDE,VIEW2
import shell37,overlay37
f=z.f
Q=STATE+0x100
MODE='session37'
f.CASES[MODE]=[]
f.MODES=tuple(f.CASES)
original=z.boot
def boot(mode):
    worker,manager=original(mode)
    if mode==MODE:
        # Jump from VA to VA+0x4000 inside the manager's private user tree.
        manager=manager[:20]+struct.pack('<I',5)+manager[24:32]+bytes.fromhex('e9fb3f0000')+bytes(155)
    return [worker,manager]

class Loader(z.Loader):
    def l(self,n):
        super().l(n)
        if n=='loader_after_publish_1':
            a=self.a
            a.r('488d05','desktop_code')
            a.h('4883c805 498dbc2420300000 b9'+d(self.pages))
            a.l('shell_rx');a.h('48ab 480500100000 ffc9');a.r('0f85','shell_rx')

class Calls(z.Calls):
    def h(self,s):
        if s=='4983be500000002f':
            super().h(s)
            self.a.r('0f86','r37_known')
            self.a.h('4983be500000003f')
            self.a.l('r37_known')
        else:super().h(s)

class Route(z.g.Layer):
    def l(self,n):
        self.a.l(n)
        if n=='ui_dispatch':
            self.a.h('49837e503b');self.a.r('0f83','desktop_request')
        if n=='gui_init':self.a.h('41c787'+d(Q+8)+d(1))
    def h(self,s):
        self.a.h(s)
        if s=='418b87'+d(0x1990b0+16):
            self.a.h('83f858');self.a.r('0f85','desktop_input')

def authority(a):
    h,j,L=a.h,a.r,a.l
    def br(c,n):j('0f'+c,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def err():h('4885c0');br('88','file_abort')
    # F1, Tab and F9-F11 leave client focus immediately. F12 is always
    # the resident's emergency restart key. No client receives modal input.
    L('desktop_input')
    h('4983bf'+d(R)+'05');br('84','ui_return')
    for key in (59,15,67,68,87):
        h('83f8%02x'%key);br('84','grab')
    h('4183bf'+d(Q+8)+'00');br('85','enqueue')
    h('837d0000');br('84','ui_return')
    h('498b8f'+d(STATE+80)+'83f910');br('83','ui_overflow')
    h('4189848f'+d(STATE+128)+'49ff87'+d(STATE+80));go('ui_return')
    L('grab');h('41c787'+d(Q+8)+d(1)+'50');call('ui_flush');h('58')
    L('enqueue');h('418b8f'+d(Q)+'83f910');br('83','ui_overflow')
    h('4189848f'+d(Q+32)+'41ff87'+d(Q)+'49ff87'+d(Q+16));go('ui_return')
    # app_dispatch authenticated the executing CR3 and loader receipt.
    L('desktop_request')
    h('49837e503f');br('84','app_notification')
    h('41f787'+d(cap(16)+24)+d(4096));br('84','ui_denied')
    for s in ('4983fc01','49837e6010','49837e6801','4983bf'+d(cap(16)+32)+'01'):
        h(s);br('85','ui_denied')
    # The two immutable loader packages must still occupy the reserved IDs.
    for i in range(2):
        h('4983bf'+d(C+64+32*i+24)+f'{2+i:02x}');br('85','ui_denied')
    h('48bd'+q(U)+'498b4650 83f83c');br('84','desktop_publish')
    h('83f83d');br('84','desktop_raise')
    h('83f83e');br('84','desktop_file')
    # Fixed-size data snapshot: user files only, then launchable catalog
    # identities, then current app generations. Never copy app-private data.
    h('498db7'+d(0x19d500)+'488dbd00040000 b9a0000000 f348a5')
    h('498db7'+d(ROWS)+'41b820000000')
    L('catalog_next');h('31c0 837e1001');br('85','catalog_skip')
    h('f7460808000000');br('84','catalog_skip')
    h('8b560c ffca 490fa397'+d(POL+24));br('82','catalog_skip')
    h('8b06')
    L('catalog_skip');h('ab 4883c620 41ffc8');br('85','catalog_next')
    h('31c0 b920000000 f348ab 488dbda0090000 498db7'+d(LIVE+512)+'498d97'+d(pool(2))+'b90e000000')
    L('task_next');h('48833e00');br('84','task_skip')
    h('488b02 488907 488b06 48894708')
    L('task_skip');h('4881c600010000 4881c280000000 4883c710 ffc9');br('85','task_next')
    h('498b87'+d(LIVE)+'488985800a0000 498b87'+d(TICK)+'488985880a0000')
    h('31c0 488985900a0000 49837e5801');br('84','pool_return')
    h('31c0 418b8f'+d(Q)+'85c9');br('84','app_message')
    h('498dbf'+d(Q+32)+'8b07 488d7704 ffc9 41898f'+d(Q)+'f3a5 c70700000000 49ff87'+d(Q+24))
    go('pool_return')
    L('app_message')
    h('418b8f'+d(Q+128)+'85c9');br('84','pool_return')
    h('498dbf'+d(Q+144)+'488b17 488995900a0000 488d7708 ffc9 41898f'+d(Q+128)+'f348a5 48ab')
    go('pool_return')
    L('app_notification')
    h('4983fc02');br('82','ui_denied')
    h('4d396660');br('85','ui_denied')
    h('4c89e0 48c1e005 41f78407'+d(C+72)+d(8));br('84','ui_denied')
    h('4c89e2 48c1e208 498b4658 4883f801');br('87','ui_invalid')
    h('498b7668 4885f6');br('84','ui_denied')
    h('4939b417'+d(LIVE));br('85','ui_denied')
    h('418b8f'+d(Q+128)+'83f908');br('83','ui_empty')
    h('4c89e2 48c1e207 418b9417'+d(pool(0))+'48c1e020 4809d0 498984cf'+d(Q+144)+'41ff87'+d(Q+128))
    go('ui_success')
    L('desktop_publish')
    h('83bd8000000000');br('85','keep_capture')
    h('4183bf'+d(Q)+'00');br('85','capture_done')
    h('41c787'+d(Q+8)+d(0));go('capture_done')
    L('keep_capture');h('41c787'+d(Q+8)+d(1))
    L('capture_done');h('48be'+q(VA+0x3000)+'498dbf'+d(SIDE)+'b900010000 f348a5')
    h('498daf'+d(LIVE));call('ui_full');go('ui_success')
    L('desktop_raise')
    h('498b4658 4883f802');br('82','ui_invalid')
    h('4883f810');br('83','ui_invalid')
    h('498daf'+d(LIVE)+'4889c2 c1e208 498b7670 4885f6');br('84','ui_denied')
    h('4839741500');br('85','ui_denied')
    h('8b4d04 488d7d20 f2ae');br('85','ui_absent')
    h('4889fe 48ffcf f3a4 8807 894500');call('ui_flush');call('ui_full');go('ui_success')
    # Only writable namespace IDs 4..8, parent root or a user directory.
    # REQ and ATA command state are serialized under the manager ticket.
    L('desktop_file')
    h('8b8588000000 83f801');br('84','parent_ok')
    h('83f804');br('82','ui_denied')
    h('83f808');br('87','ui_denied')
    L('parent_ok');h('8b8580000000 83f806');br('82','ui_invalid')
    h('83f80a');br('87','ui_invalid')
    h('83f808');br('82','id_ok')
    h('8b8594000000 83f804');br('82','ui_denied')
    h('83f808');br('87','ui_denied')
    L('id_ok');h('8b8d90000000 81f9c0000000');br('87','ui_invalid')
    h('488db500010000 498dbf'+d(REQ)+'b904000000 f348a5')
    h('488db500010000 b918000000 f348a5')
    call('fs_begin');h('4885c0');br('85','pool_return')
    h('8b8580000000 8b9d88000000 8b8d90000000 83f808');br('83','change_file')
    h('83f806 0f94c0 0fb6c0 ffc0');call('fs_create');go('mutated')
    L('change_file');h('89c2 8b8594000000 83fa08');br('85','other_op')
    call('fs_rename');go('mutated')
    L('other_op');h('83fa09');br('85','delete')
    call('fs_write');go('mutated')
    L('delete');call('fs_remove')
    L('mutated');err();call('fs_commit');go('pool_return')
    L('file_abort');h('50');call('fs_abort');h('58');go('pool_return')

def image(mod,mode=MODE,fault=False):
    if mode!=MODE:return z.image(mod,mode,fault)
    shell=shell37.body(f.k.Bytes)
    pages=(len(shell)+4095)//4096
    assert 1<=pages<=12
    Loader.pages=pages
    base=z.assets
    def assets(a):
        base(a);a.l('desktop_code');a.raw.extend(shell.ljust(pages*4096,b'\xcc'))
    # Give the pinned desktop launch/close + desktop rights, excluding
    # registry administration, package import and key policy changes.
    old_session=f.session
    class Grants(z.g.Layer):
        def h(self,s):
            if s=='49c787'+d(cap(16)+24)+d(2042):s='49c787'+d(cap(16)+24)+d(4096+48)
            self.a.h(s)
    scene=z.scene
    def emit(a,burst):
        scene.emit(Route(a),burst);authority(a)
    with patch.object(f,'session',lambda a:old_session(Grants(a))),patch.object(z,'assets',assets),patch.object(z,'Calls',Calls),patch.object(z,'Loader',Loader),patch.object(z,'boot',boot), \
         patch.object(z,'scene',SimpleNamespace(emit=emit,END=scene.END,SNAP=scene.SNAP,BACK=scene.BACK)),patch.object(z,'render',overlay37):
        return z.image(mod,mode,fault)
