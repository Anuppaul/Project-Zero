"""Native import, verification and catalog publication at the R33-F join point."""
import distribution40 as dist
import net39 as net
from net39 import w,z,d,board,patch,f
from registry_abi import *
M=private(1)
INFO=M+0xb40
V=REG+0x200
NAMES=CAT+64
TITLE=WORK+65792+8
# PENDING types 4 preview, 5 publish, 6 inspect installed, 7 revoke, 8 unlink.
class Routes(net.Routes):
    def h(self,s):
        if s=='498db7'+d(0x19d500)+'488dbd00040000 b9a0000000 f348a5':
            self.a.h('498db7'+d(NAMES)+'488dbd000c0000 b930000000 f348a5')
            self.a.h('498db7'+d(ROWS)+'488dbd800d0000 b920000000')
            self.a.l('version_copy');self.a.h('8b4604 ab 4883c620 ffc9');self.a.r('0f85','version_copy')
        super().h(s)

class Board(z.g.Layer):
    def l(self,name):
        self.a.l(name)
        if name=='peripheral_action':
            self.a.h('83bdd800000009');self.a.r('0f83','market_command')

class Registry(z.g.Layer):
    def h(self,s):
        a=self.a
        if s=='4983bf'+d(PENDING)+'02':
            a.h('4983bf'+d(PENDING)+'04');a.r('0f83','market_step')
        if s=='837d1002':
            # State 3 is a locally revoked row, still holding a version floor.
            a.h('837d1003');a.r('0f84','mount_next')
        if s=='498b87'+d(POL+8) and 'step_policy' in a.labels and 'policy_apply40' not in a.labels:
            a.l('policy_apply40')
        if s=='493b87'+d(pool(2)) and 'step_remove' not in a.labels and 'app_apply40' not in a.labels:
            a.l('app_apply40')
        a.h(s)
    def l(self,n):
        a=self.a;a.l(n)
        if n=='step_selected':
            # Metadata is committed in the same TPM-bound catalog as the hash.
            a.h('6bca0c 498b87'+d(TITLE)+'4989840f'+d(NAMES+8192)+'418b87'+d(TITLE+8)+'4189840f'+d(NAMES+8192+8))
    def r(self,op,n):
        self.a.r(op,n)
        if op=='e8' and n=='cat_commit':
            self.a.h('4885c0');self.a.r('0f85','step_io')
            self.a.r('e8','retire40')

def emit(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(cc,n='step_bad'):j('0f'+cc,n)
    def go(n):j('e9',n)
    def load(x):h('498b87'+d(x))
    def save(x):h('498987'+d(x))
    def setv(x,v):h('49c787'+d(x)+d(v))
    def cmp(x,v):h('4983bf'+d(x)+'%02x'%v)
    def cp(x,y,n):h('498db7'+d(x)+'498dbf'+d(y)+'b9'+d(n)+'f3a4')
    def err(n):h('48c7c0'+d(n));go('step_result')
    def good():h('31c0');go('step_result')
    def guard():h('4885c0');br('85','step_result')
    def title(addr,index):
        h('6bca0c 498b840f'+d(addr));save(index)
        h('418b840f'+d(addr+8)+'418987'+d(index+8))
    L('market_command')
    h('8b85d8000000 83e805 83f808');br('87','ui_invalid')
    h('83bd800000000b');br('85','ui_denied')
    cmp(REG+8,1);br('85','pool_registry_closed')
    cmp(PENDING,0);br('85','ui_empty')
    h('8b95e0000000 83fa20');br('83','ui_invalid')
    h('498997'+d(PENDING+8));save(PENDING);go('ui_success')

    # An eight-sector bounce buffer is the only NVMe DMA destination. The
    # last read is one sector. Fixed strides prevent a file choosing any LBA.
    L('parcel_read')
    h('53 55 4154 4155 4156 498daf'+d(board.D)+'49bc'+q(board.MM))
    h('83bdc000000009');br('85','parcel_missing')
    h('458bb7'+d(PENDING+8)+' 4569f6'+d(dist.SPAN)+'4183c640 4531c0')
    L('parcel_block')
    h('bb01000000 b802000000');call('nv_new')
    h('c7470401000000 488d8500a00000 48894718 44897728 c7473007000000 4183f812')
    br('85','parcel_issue');h('c7473000000000')
    L('parcel_issue');call('nv_submit');h('85c0');br('85','parcel_error')
    h('4489c7 c1e70c 498dbc3f'+d(WORK)+'488db500a00000 b900020000 4183f812')
    br('85','parcel_copy');h('6a4059')
    L('parcel_copy');h('f348a5 4183c608 41ffc0 4183f801');br('85','parcel_more')
    h('48b8'+b'PZAPP006'.hex()+'493987'+d(WORK));br('85','parcel_ok')
    L('parcel_more');h('4183f813');br('82','parcel_block')
    L('parcel_ok');h('31c0');go('parcel_return')
    L('parcel_missing');h('48c7c0edffffff');go('parcel_return')
    L('parcel_error');h('818dc000000000000080 ff85dc000000 48c7c0fbffffff')
    L('parcel_return');h('415e415d415c5d5bc3')

    # Supervisor preview token commits to bytes, generation, source and kind.
    L('market_step')
    h('498dbf'+d(INFO)+'31c0 6a0859 f348ab')
    cmp(PENDING,6);br('83','installed40')
    cmp(PENDING+8,dist.SLOTS);br('83','step_bad')
    cmp(PENDING,4);br('85','parcel_again')
    setv(V,0)
    L('parcel_again')
    call('parcel_read');guard()
    load(WORK);h('4885c0');br('84','step_missing')
    h('48ba'+b'PZKEY004'.hex()+'4839d0');br('84','policy40')
    call('pkg_verify');guard()
    # Reserve publisher 1 and the platform identities. Bits 20..31 must
    # identify exactly this authenticated publisher in the external namespace.
    h('418b87'+d(WORK+28)+'83f802');br('82','step_denied')
    h('0500040000 418b97'+d(WORK+12)+'89d1 c1e914 39c1');br('85','step_denied')
    h('f7c2ffff0f00');br('84')
    h('413b97'+d(WORK+65792));br('85')
    h('4181bf'+d(WORK+65796)+b'PZ40'.hex());br('85')
    h('4183bf'+d(WORK+36)+'14');br('82')
    h('41f787'+d(WORK+16)+d(8));br('84','step_denied')
    h('498db7'+d(TITLE)+'803e20');br('86')
    h('6a0c59')
    L('title40');h('ac 2c20 3c5e');br('87')
    h('ffc9');br('85','title40')
    setv(INFO,1)
    for src,dst in [(12,4),(24,8),(28,12),(16,16)]:h('418b87'+d(WORK+src)+'418987'+d(INFO+dst))
    cp(TITLE,INFO+32,12)
    h('418b87'+d(WORK+12));call('cat_find')
    h('4885ff');br('84','package_hash40')
    h('8b4704 418987'+d(INFO+24)+'8b4710 418987'+d(INFO+20))
    L('package_hash40');h('ba'+d(74240));go('seal_preview')
    L('policy40');call('policy_verify');guard()
    setv(INFO,2);cp(WORK+8,INFO+8,4);cp(WORK+16,INFO+12,4);cp(WORK+24,INFO+16,4)
    cp(POL+8,INFO+24,4)
    # The desktop cannot revoke the two pinned services' application publisher.
    h('41f687'+d(WORK+24)+'01');br('85','step_denied')
    h('ba000a0000')
    L('seal_preview')
    h('498d8f'+d(WORK)+'4d8d87'+d(DIGEST));call('n_sha256')
    cmp(PENDING,5);br('84','activate40')
    cp(DIGEST,V+32,32);load(CAT+8);save(V+16);load(PENDING+8);save(V+8);setv(V,1);good()
    L('activate40')
    cmp(V,1);br('85','step_stale')
    setv(V,0)
    for x,y in [(V+8,PENDING+8),(V+16,CAT+8)]:
        load(x);h('493b87'+d(y));br('85','step_stale')
    h('498db7'+d(V+32)+'498dbf'+d(DIGEST)+'6a0459 f348a7');br('85','step_stale')
    cmp(INFO,2);br('84','apply_keys40')
    # Reuse the active-slot exclusion, version floor, allocation and durable
    # commit from the canonical v6 writer. Signature and namespace checked above.
    h('418b87'+d(WORK+12));go('app_apply40')
    L('apply_keys40')
    load(WORK+8);save(OUT+24);go('policy_apply40')

    # Inspect by catalog index, including a revoked or uninstalled version.
    # An installed package is read back and reauthenticated via reg_admit.
    L('installed40');load(PENDING+8);h('89c2 c1e005 498dac07'+d(ROWS)+'8b4500 85c0');br('84','step_missing')
    h('3d00002040');br('82','step_denied')
    setv(INFO,3);h('418987'+d(INFO+4))
    for src,dst in [(4,8),(12,12),(8,16),(16,20),(4,24)]:
        h('8b45%02x'%src+'418987'+d(INFO+dst))
    title(NAMES,INFO+32)
    cmp(PENDING,6);br('85','change40')
    setv(V,0);load(PENDING+8);save(V+8);load(CAT+8);save(V+16);load(INFO+4);save(V+24);setv(V,2)
    h('837d1001');br('85','inspect_done40')
    h('8b450c ffc8 490fa387'+d(POL+24));br('83','verify_disk40')
    h('41c787'+d(INFO+20)+d(4));go('inspect_done40')
    L('verify_disk40');h('8b4500');call('reg_admit');h('4885c0');br('84','step_bad')
    L('inspect_done40');good()
    L('change40');cmp(V,2);br('85','step_stale')
    setv(V,0)
    for x,y in [(V+8,PENDING+8),(V+16,CAT+8),(V+24,INFO+4)]:
        load(x);h('493b87'+d(y));br('85','step_stale')
    h('837d1002');br('84','step_missing')
    cmp(PENDING,7);br('85','unlink40')
    h('837d1001');br('85','step_stale')
    h('c7851020000003000000');go('step_commit')
    L('unlink40')
    h('8b4500')
    for i in range(2,N):
        h('493b87'+d(pool(i)));br('84','step_denied')
    h('31c0 48898508200000 48898518200000 c7851020000002000000 488dbd00240000 6a0459 f348ab')
    go('step_commit')

    # Retire the matching live identity before another application slice.
    L('retire40');cmp(PENDING,7);br('85','retire_done40')
    h('418b87'+d(INFO+4)+'498d97'+d(pool(2))+'498d8f'+d(R+512)+'41b80e000000')
    L('retire_scan40');h('483902');br('85','retire_next40')
    h('48833901');br('85','retire_cancel40')
    h('48c70103000000');go('retire_done40')
    L('retire_cancel40');h('31c0 488902 48894208');go('retire_done40')
    L('retire_next40');h('4881c280000000 4881c100010000 41ffc8');br('85','retire_scan40')
    L('retire_done40');h('31c0 c3');L('market_end')

def extensions(old,dev):
    def records(a,modulus):
        old(Registry(a),modulus)
        assert all(n in a.labels for n in ('policy_apply40','app_apply40','mount_next'))
        emit(a)
    def board_code(a):dev(Board(a))
    return records,board_code
