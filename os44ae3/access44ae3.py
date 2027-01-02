"""R44-V. Hand placed x86-64 instructions for the Files picker and PZFS read grants."""
import sys
from pathlib import Path
from contextlib import contextmanager
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os44a'))
import browser44 as base
from registry_abi import d,q,U
import lab43u as rig
from lab43u import k
import desktop43u
import audit40

# Beyond the R43-U expansion header, below the scatter allocator at D+0x60000.
RECORD = k.D+0x57000
SLOT, INCARNATION, VERSION, CHOICE, SIZE, TICKET, BUSY, VALID, START, ERROR, READS, DELIVERED, REFUSED, DROPS = (
    RECORD+i*8 for i in range(14))
NAME = RECORD+128
COUNT,INDEX,ADDING,LOCKED,SELECTION= [RECORD+i for i in (208,212,216,220,256)]
CACHE = k.D+0x58000
WINDOW = 32768
QUANTUM = 2048
MAGIC = 0x443442
assert k.XHEADER+4096 <= RECORD and CACHE+WINDOW == k.D+0x60000
LIVE = audit40.LIVE


def picker(a):
    h,L,j = a.h,a.l,a.r
    # Shared submission for O, X/V and A. Preserve the selected operation.
    h('6a3758 4183fc18 741c')
    L('browser_revoke')
    h('6a3858 4183fc2d 7413 4183fc2f 740d')
    # Use relocations for the non-picker exit.
    h('6a3958 4183fc1e');j('0f85','browser_existing')
    L('submit_pick_u')
    h('50 8985d8000000 6a1059 6a015a 6a3e58 cd80 59 83a5d800000000')
    h('83f938');j('0f84','revoked_u')
    h('4885c0'); j('0f88','browser_problem')
    h('89c3 488bb5c0020000'); j('e9','focus')
    L('revoked_u')
    j('488d35','browser_revoked'); j('e9','browser_note')
    L('browser_problem')
    for err,tag in [(3,'missing'),(22,'type'),(16,'busy')]:
        h('83f8%02x'%(256-err)); j('0f84','browser_'+tag)
    j('488d35','browser_stale'); j('e9','browser_note')
    for tag in ['missing','type','busy']:
        L('browser_'+tag); j('488d35','browser_msg_'+tag); j('e9','browser_note')
    L('browser_note'); j('e8','notify'); j('e9','refresh')
    for tag,text in [('revoked','Browser permission revoked'),('msg_missing','Launch Zero Browser first'),
                     ('msg_type','Select a dense HTML file'),('msg_busy','Files busy / try again'),
                     ('stale','Volume changed / select again')]:
        L('browser_'+tag); a.raw.extend(text.encode().ljust(32,b'\0'))
    L('browser_existing')


def service(a):
    h,L,j = a.h,a.l,a.r
    def br(cc,tag): j('0f'+cc,'file_'+tag)
    def go(tag): j('e9','file_'+tag)
    def call(tag): j('e8','file_'+tag)
    def label(tag): L('file_'+tag)
    def set32(x,n): h('41c787'+d(x)+d(n))
    def eq(x,n): h('4181bf'+d(x)+d(n))
    def get(x): h('498b87'+d(x))
    def put(x): h('498987'+d(x))
    def ret(n): h('48c7c0'+d(n)+'c3')
    # Protected manager path. Only the authenticated desktop may mint a
    # ticket. The selection is resolved again against the mounted directory.
    label('pick')
    h('9c fa fc 53 55 4154 4155 4156 4989ec 4c89fd')
    call('issue'); j('e9','j_answer')
    label('issue')
    h('4183bc24d800000038'); br('84','drop')
    h('4183bc24800000000c'); br('85','denied')
    for x in (k.STATUS,k.BG,BUSY):
        eq(x,0);br('85','busy')
    eq(k.MOUNT,1);br('85','stale')
    get(k.GEN);h('493b8424200e0000');br('85','stale')
    h('418b8424280e0000 418987'+d(k.IN+8))
    set32(k.OP,36)
    j('e8','j_locate');h('85c0');br('85','stale')
    h('498b9f'+d(k.ROW)+'833b01');br('85','invalid')
    h('488d7b10 31c0 6a4059 f2ae');br('85','invalid')
    h('4183bc24d800000039');br('84','attachment')
    # The final suffix must be .html, with at least one basename character.
    h('83f939');br('87','invalid')
    h('807ffa2e');br('85','invalid')
    h('8b47fb 0d20202020 3d68746d6c');br('85','invalid')
    label('attachment')
    h('8b4308 85c0');br('84','invalid')
    h('b902000000 498db7'+d(audit40.pool(2))+'498dbf'+d(LIVE+512))
    label('find')
    h('813e'+d(base.IDENT));br('85','advance')
    h('48833f00');br('85','live')
    label('advance')
    h('4881c680000000 4881c700010000 ffc1 83f910');br('82','find')
    ret(-3)
    label('live')
    # Keep earlier choices only for an explicit Add by the same instance
    # on the same volume revision. A new instance cannot inherit the list.
    h('488b07 493b87'+d(INCARNATION));br('85','new_list')
    eq(LOCKED,0);br('85','busy')
    eq(ADDING,1);br('85','new_list')
    h('4183bc24d800000039');br('85','new_list')
    h('498b97'+d(k.GEN)+'493b97'+d(VERSION));br('85','stale')
    go('list_ready')
    label('new_list');set32(COUNT,0);set32(LOCKED,0)
    label('list_ready')
    eq(COUNT,4);br('83','busy')
    set32(ADDING,0);set32(INDEX,0)
    h('488b07 49898424c0020000');put(INCARNATION)
    h('49898f'+d(SLOT))
    get(k.GEN);put(VERSION)
    h('418b87'+d(k.IN+8));put(CHOICE)
    h('8b4308');put(SIZE)
    h('488d7310 498dbf'+d(NAME)+'6a0859 f348a5')
    h('418b8424d8000000 418987'+d(RECORD+200))
    h('418b87'+d(COUNT)+'498d94c7'+d(SELECTION))
    h('418b87'+d(CHOICE)+'8902 8b4308 894204 41ff87'+d(COUNT))
    set32(VALID,0);set32(ERROR,0)
    h('49ff87'+d(TICKET));get(SLOT);h('c3')

    # The UI dispatcher has checked the running task, rights, CR3, window
    # and generation. RBX selects the extension of the UI status call.
    label('client')
    h('49817e58'+d(MAGIC));j('0f85','ui_clock')
    h('9c fa fc 53 55 4154 4155 4156 48bd'+q(U))
    call('read');h('415e 415d 415c 5d 5b 9d');j('e9','pool_return')
    label('read')
    h('4d3ba7'+d(SLOT));br('85','denied')
    get(INCARNATION);h('493b4668');br('85','denied')
    h('4489e0 c1e005 4181bc07'+d(audit40.b.C+64+24)+d(base.IDENT));br('85','denied')
    # A read-only poll while Files refreshes the mount must not discard the list.
    # Only the picker ends Add. Reads and new selections still check the volume.
    eq(ADDING,1);br('85','check_mount')
    h('83bd2404000000');br('84','zero')
    label('check_mount')
    eq(k.MOUNT,1);br('85','expired')
    get(k.GEN);h('493b87'+d(VERSION));br('85','expired')
    h('8b8524040000 85c0');br('84','probe')
    get(TICKET);h('483b8530040000');br('85','stale')
    h('83bd2404000002');br('84','drop')
    h('83bd2404000003');br('84','add')
    h('83bd2404000004');br('84','next')
    h('83bd2404000001');br('85','denied')
    eq(ERROR,0);br('85','error')
    get(SIZE);h('488b9528040000 4829d0');br('82','invalid')
    br('84','zero')
    h('f7c2ff070000');br('85','invalid')
    eq(BUSY,0);br('85','later')
    h('4889d1 4881e10080ffff')
    eq(VALID,1);br('85','schedule')
    h('493b8f'+d(START));br('85','schedule')
    # Clip the delivery at the logical EOF, never exposing block padding.
    h('b9'+d(QUANTUM)+'4839c8 480f47c1 89c1 81e2ff7f0000')
    h('498db417'+d(CACHE)+'488dbd00080000 f3a4')
    h('490187'+d(DELIVERED)+'c3')
    label('add')
    eq(RECORD+200,57);br('85','denied')
    eq(LOCKED,0);br('85','busy')
    eq(COUNT,4);br('83','busy')
    set32(ADDING,1);ret(0)
    label('next')
    eq(RECORD+200,57);br('85','denied')
    eq(BUSY,0);br('85','busy')
    h('418b87'+d(INDEX)+'413b87'+d(COUNT));br('83','invalid')
    h('498d94c7'+d(SELECTION)+'8b02');put(CHOICE)
    set32(VALID,0);set32(LOCKED,1)
    h('41ff87'+d(INDEX)+'8b4204');put(SIZE);h('c3')
    label('probe')
    get(TICKET);h('483b8530040000');br('84','zero')
    h('48898530040000');get(SIZE);h('48898538040000')
    h('498db7'+d(NAME)+'488dbd40040000 6a0859 f348a5')
    eq(RECORD+200,57);br('85','html_grant');ret(2)
    label('html_grant');ret(1)
    label('schedule')
    for x in (k.STATUS,k.BG):
        eq(x,0);br('85','later')
    h('49898f'+d(START))
    # Only the resident supplies generation, ordinal, operation and offset.
    # Run worker zero asynchronously and wait for the ordinary hash check.
    get(VERSION);put(k.IN)
    get(CHOICE);put(k.IN+8)
    h('31c0')
    for x in (k.IN+40,k.OFFSET,k.ROW,k.DST,k.CANCEL,k.PROGRESS,k.BOUND,k.SLICES,k.WAITS,k.JOB+160,VALID):
        put(x)
    for x,n in [(k.OP,36),(k.STAGE,1),(BUSY,1),(k.STATUS,1)]:
        set32(x,n)
    for x in (k.SERIAL,k.LEASES,READS):
        h('49ff87'+d(x))
    h('41ff87'+d(k.LIVECOUNT)+'41838f'+d(k.READY)+'01')
    label('later');ret(-11)
    label('denied');h('49ff87'+d(REFUSED));ret(-13)
    label('expired');call('drop')
    label('stale');ret(-116)
    label('invalid');ret(-22)
    label('busy');ret(-16)
    label('error');ret(-5)
    label('drop')
    set32(ADDING,0);set32(LOCKED,0);set32(COUNT,0)
    h('31c0');put(SLOT);put(VALID);put(INCARNATION)
    h('49ff87'+d(DROPS))
    eq(BUSY,1);br('85','zero')
    set32(k.CANCEL,1)
    label('zero');h('31c0 c3')

    # Only the foreground authenticated read stages bytes. Copy on both
    # attempts so a verified mirror completely replaces a failed first pass.
    label('capture')
    eq(BUSY,1);br('85','return')
    h('4c39fd');br('85','return')
    h('418b87'+d(k.PAGE)+'48c1e00c 492b87'+d(START)+'483d'+d(WINDOW));br('83','return')
    h('498dbc07'+d(CACHE)+'498db7'+d(k.BUF)+'b900020000 f348a5')
    label('return');h('c3')
    label('complete')
    h('4c39fd');br('85','return')
    eq(BUSY,1);br('85','return')
    eq(k.STATUS,3);br('85','return')
    set32(BUSY,0);set32(k.STATUS,0)
    eq(k.RESULT,0);br('85','failed')
    eq(SLOT,0);br('84','return')
    set32(VALID,1);h('c3')
    label('failed');set32(ERROR,1);h('c3')


@contextmanager
def profile():
    old_emit, old_pool, desktop = k.emit,k.pool,desktop43u.desktop
    class Volume(k.abi.z.g.Layer):
        def h(self,s):
            if s == '83bdd800000020':
                self.a.h('83bdd800000039');self.a.r('0f84','file_pick')
                self.a.h('83bdd800000037');self.a.r('0f84','file_pick')
                self.a.h('83bdd800000038');self.a.r('0f84','file_pick')
            self.a.h(s)
        def l(self,tag):
            self.a.l(tag)
            if tag in ('j_page_in','j_park','j_unmount'):
                self.a.r('e8',{'j_page_in':'file_capture','j_park':'file_complete','j_unmount':'file_drop'}[tag])
    class Desktop(k.abi.z.g.Layer):
        def l(self,tag):
            self.a.l(tag)
            if tag == 'j_ready':
                self.a.h('4183fd02');self.a.r('0f85','browser_other_mode')
                self.a.h('4183fc2d');self.a.r('0f84','browser_revoke')
                self.a.l('browser_other_mode')
            if tag == 'j_list_keys':
                picker(self.a)
    def volume(a,*args):
        old_emit(Volume(a),*args)
    def pool(a):
        hits=[i for i,(_,key) in enumerate(a.fix) if key=='ui_clock']
        assert len(hits)==1,hits
        a.fix[hits[0]]=(a.fix[hits[0]][0],'file_client')
        old_pool(a)
        service(a)
    def shell(a):
        desktop(Desktop(a))
        old_tip=b'V Volume   N File   D Folder   R Rename   Del'.ljust(48,b'\0')
        new_tip=b'V Volume  X Revoke browser  N File  D Folder'
        assert a.raw.count(old_tip)==1
        a.raw[:]=a.raw.replace(old_tip,new_tip.ljust(48,b'\0'))
        src=b'B Copy or H Resize in background    U Unmount'
        assert a.raw.count(src)==1
        a.raw[:]=a.raw.replace(src,b'O Open  A Attach  V Revoke  B Copy  H Size'.ljust(len(src)))
        assert len(a.raw)<=49152,len(a.raw)
    with patch.object(k,'emit',volume),patch.object(k,'pool',pool),patch.object(desktop43u,'desktop',shell):
        yield
