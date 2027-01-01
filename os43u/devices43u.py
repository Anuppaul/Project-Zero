"""Q35 controller bootstrap, admin negotiation and per-slot completion paths."""
from native43j import d,q,D,MM,storage38,FIRST

from layout43u import *
LIMIT,SECOND,INFLIGHT,OTHER,TOGETHER=D+0x3600,D+0x3608,D+0x9710,D+0x9720,D+0x3620
ACTIVE,OVERLAP,OWNER=D+0x9700,D+0x3410,D+0x3400

def discover(a):
    h,r,L=a.h,a.r,a.l
    def fail(cc):r('0f'+cc,'j_bad')
    h('41c787'+d(SECOND)+d(0)+'41c787'+d(LIMIT)+d(SLOTS))
    h('41c787'+d(ONLINE)+d(3)+'41c787'+d(DOCK)+d(0)+'41c787'+d(MODE)+d(0))
    h('41c787'+d(PRIMARY_BAY)+d(0)+'41c787'+d(ELASTIC)+d(0))
    for idx,base in enumerate(CONTROLLERS[:2]):
        tag='j_pci'+str(idx)
        h('498daf'+d(base)+'498db7'+d(0x192100)+'418b8f'+d(0x192008))
        h('ffc9 81f9ff000000');fail('87')
        h('ffc1')
        L(tag);h('813e'+d(0x80005800+idx*0x800));r('0f84',tag+'ok')
        h('4883c62c ffc9');r('0f85',tag)
        r('e9','j_single' if idx else 'j_bad')
        L(tag+'ok')
        if not idx:
            h('817e04361b0c00');r('0f85','o_flat')
            h('41c787'+d(PRIMARY_BAY)+d(1))
            r('e8','o_dock');h('85c0');r('0f84','o_primary_found');fail('88')
            # A live remount with an empty, known bay must still verify
            # the secondary identity, role, deployment and TPM directory.
            h('41c787'+d(ONLINE)+d(2))
            r('e9','o_primary_found')
            L('o_flat')
        if idx:
            h('817e04361b0c00');r('0f85','n_flat')
            h('4183bf'+d(PRIMARY_BAY)+'00');fail('85')
            h('41c787'+d(DOCK)+d(1)+'41c787'+d(SECOND)+d(1))
            r('e8','n_dock');h('85c0');r('0f84','j_single');fail('88')
            h('41c787'+d(ONLINE)+d(1));r('e9','j_single')
            L('n_flat')
        h('817e04'+d(0x00101b36));fail('85')
        h('8b4608 c1e808 3d02080100');fail('85')
        h('8b460c 83e006 83f806');fail('85')
        h('f7461000007f00');fail('85')
        h('488b4614 89c2 81e2ff3f0000 83fa04');fail('85')
        h('4889c2 48c1ea20 85d2');fail('84')
        h('81fa00010000');fail('83')
        h('4883e0f0 48894520')
        if not idx:L('o_primary_found')
    h('493b87'+d(CONTROLLERS[0]+32));fail('84')
    h('41c787'+d(SECOND)+d(1))
    L('j_single')
    h('4183bf'+d(PRIMARY_BAY)+'00');r('0f84','o_topology_ok')
    h('4183bf'+d(SECOND)+'01');fail('85')
    L('o_topology_ok')
    for idx,base in enumerate(CONTROLLERS[:2]):
        if not idx:
            h('4183bf'+d(ONLINE)+'02');r('0f84','o_other_init')
        if idx:
            L('o_other_init')
            h('4183bf'+d(SECOND)+'00');r('0f84','j_initialized')
            h('4183bf'+d(ONLINE)+'01');r('0f84','j_initialized')
        h('498daf'+d(base));r('e8','m_init'+str(idx))
        h('85c0');fail('85')
        if not idx:h('418b87'+d(LIMIT)+'418987'+d(GRANT))
    L('j_initialized')
    h('498daf'+d(D)+'41c787'+d(D+192)+d(9))

def admin(a,n,eui,index):
    # Keep the R38 UC/NX setup, reset and Identify sequence. Each function
    # owns a PT and a controller-relative set of rings and status words.
    h,r,L=a.h,a.r,a.l
    tag='m'+str(index)+'_'
    def target(k):return 'j_'+k if k in ('nv_new','nv_submit') else tag+k
    def bad(cc='85'):r('0f'+cc,tag+'nv_fail')
    def new(op):h('31db b8'+d(op));r('e8','j_nv_new')
    def issue():r('e8','j_nv_submit');h('85c0');bad()
    def namespace(mirror,ns):
        new(6);h('488d8500900000 48894718 c74704'+d(ns));issue()
        if index>=2:
            # Controller-integrated NS1. Use the full provisioned serial.
            h('4883bd7890000000');bad()
            h('488b8500900000 483d10000000');bad('82')
            h('483d00000020');bad('87')
            h('a907000000');bad()
            h('483b8508900000');bad()
            if index==2:
                h('4183bf'+d(XUNIT)+'00');r('0f85',tag+'geometry')
                h('418987'+d(XUNIT))
                L(tag+'geometry')
            h('413b87'+d(XUNIT));bad()
        elif index:
            h('4183bf'+d(SPARE)+'00');r('0f85','n_builtin_ns')
            h('48b8'+(eui^1).to_bytes(8,'big').hex()+'48398578900000');bad()
            r('e9','n_eui_ok')
            L('n_builtin_ns')
            # QEMU's controller-attached drive exports no namespace EUI.
            # Require the distinct full 20-byte serial bound in this image.
            h('4883bd7890000000');bad()
            L('n_eui_ok')
        else:
            if not mirror:
                h('4183bf'+d(RETURNED)+'00');r('0f84','o_check_eui')
                h('4883bd7890000000');bad()
                r('e9','o_end_eui')
                L('o_check_eui')
            h('48b8'+(eui^mirror).to_bytes(8,'big').hex()+'48398578900000');bad()
            if not mirror:L('o_end_eui')
        if index<2:h('48b8'+q(n-33-FIRST+8 if mirror else n)+'48398500900000');bad()
        h('0fb6851a900000 83e01f 6683bc858090000000');bad()
        h('80bc858290000009');bad()
    class Stop(Exception):pass
    class Init:
        def l(self,k):
            L(target(k))
            if k in ('nv_disabled','nv_enable'):
                h('f7c1ff070000');r('0f85',tag+k+'_check')
                r('e8','j_suspend');L(tag+k+'_check')
        def r(self,op,k):r(op,target(k))
        def h(self,s):
            if s=='c785c0000000'+d(4):raise Stop
            if s.startswith('48b8'+b'PZ38-LAB'.hex()):
                serial=(b'PZ43M-DUP' if index else b'PZ43G-LAB').ljust(20,b' ')
                def check(sn):
                    for off in (0,8):
                        h('48b8'+sn[off:off+8].hex()+'483985'+d(0x9004+off));bad()
                    h('81bd14900000'+sn[16:].hex());bad()
                if index>=2:
                    check((('PZPA','PZPB','PZPC','PZPD')[index-2]+f'{eui:016X}').encode())
                    s='31c0'
                    h(s)
                    return
                if index:
                    h('41c787'+d(SPARE)+d(0))
                    h('48b8'+serial[:8].hex()+'48398504900000');r('0f84','n_old_serial')
                    h('4183bf'+d(DOCK)+'01');bad()
                    check(f'PZRN{eui:016X}'.encode())
                    h('41c787'+d(SPARE)+d(1));r('e9','n_serial_ok')
                    L('n_old_serial')
                else:
                    h('41c787'+d(RETURNED)+d(0))
                    h('48b8'+serial[:8].hex()+'48398504900000');r('0f84','o_known_serial')
                    h('4183bf'+d(PRIMARY_BAY)+'01');bad()
                    check(f'PZOP{eui:016X}'.encode())
                    h('41c787'+d(RETURNED)+d(1));r('e9','o_serial_ok')
                    L('o_known_serial')
                check(serial)
                if not index:L('o_serial_ok')
                if index:L('n_serial_ok')
                s='31c0'
            elif s.startswith('488dbd0c900000'):s='31c0'
            elif '49898700d41200' in s:
                s=s.replace('49898700d41200','498987'+d(0x12d408+8*index))
            elif s.startswith('488dbd00500000'):
                # Admin and negotiated I/O pairs. No queue recycling before RDY=0.
                s='488dbd00500000 31c0 b9'+d((SLOTS+1)*1024)+' f348ab 488dbd00020000 b9'+d((SLOTS+1)*2)+' f348ab'
            h(s)
    L('m_init'+str(index))
    try:storage38.emit(Init(),REGIONS[index])
    except Stop:pass
    h('c785c000000004000000')
    namespace(index,1)
    if not index:
        h('4183bf'+d(SECOND)+'00');r('0f85',tag+'paired')
        namespace(1,2)
        L(tag+'paired')
    # Number of Queues feature returns zero-based SQ/CQ counts. Negotiate
    # the common minimum and create only admitted queue pairs.
    new(9);h('c7472807000000 c7472c'+d((SLOTS-1)*65537));issue()
    h('8b85e0000000 0fb7d0 c1e810 39d0 0f47c2 ffc0')
    if index==1:h('418987'+d(SECOND_MAX))
    if index>=2:
        # Expansion must cover the entire surviving grant even after failover.
        h('413b87'+d(SECOND_MAX));bad('82')
    h('413b87'+d(LIMIT)+'410f4787'+d(LIMIT)+'418987'+d(LIMIT)+'83f802');bad('82')
    h('c785c000000005000000')
    # Runtime loop over the granted QIDs. Keep the induction variable
    # in the controller's own admin page across yielding admin commands.
    h('c7850001000001000000')
    L(tag+'create')
    h('8b8500010000 413b87'+d(SECOND_MAX if index else LIMIT));r('0f87',tag+'online')
    h('c1e004 c784050802000001000000')
    for op,at in ((5,0x6000),(1,0x5000)):
        new(op)
        h('8b9500010000 89d0 c1e00d 488d8405'+d(at)+'48894718')
        h('89d0 0d00000f00 894728')
        if op==1:h('c1e210 83ca01 89572c')
        else:h('c7472c01000000')
        issue()
    h('ff8500010000');r('e9',tag+'create')
    L(tag+'online');h('c785c000000009000000 ff85d8000000 31c0 c3')
    L(tag+'nv_fail');h('818dc000000000000080 ff85dc000000 6afb58 c3')

def queue(a,waits):
    h,r,L=a.h,a.r,a.l
    def busy(setbit):
        # Track commands doorbelled and not yet reaped. Keep separate masks
        # so a caller can distinguish overlapping controllers from queues.
        for addr in [ACTIVE,INFLIGHT,OTHER]:
            if addr==INFLIGHT:
                for off in (1,3,5):
                    h('49ba'+q(REGIONS[off])+'4d39d4');r('0f84','j_second_'+str(setbit))
            h('8d4bff '+('410fab8f' if setbit else '410fb38f')+d(addr))
            if addr==INFLIGHT:
                r('e9','j_count_'+str(setbit));L('j_second_'+str(setbit))
        L('j_count_'+str(setbit))
    class Stop(Exception):pass
    class Pair:
        live=False
        def l(self,k):
            if k=='nv_export':raise Stop
            if k=='nv_new':self.live=True
            if not self.live:return
            L('j_'+k)
            if k=='nv_wait':
                # A different suspended command can have fenced this
                # controller. Recheck before consuming its stale completion.
                h('85db');r('0f84','o_waiting')
                h('49ba'+q(REGIONS[0])+'4d39d4');r('0f85','o_waiting')
                h('4183bf'+d(ONLINE)+'02');r('0f85','o_waiting')
                h('4183bf'+d(MODE)+'00');r('0f84','j_nv_err')
                L('o_waiting')
                h('4183bf'+d(D+0x3638)+'40');r('0f86','u_large')
                h('f7c13f000000');r('e9','n_wait_test')
                L('u_large');h('4183bf'+d(D+0x3638)+'20');r('0f86','p_medium')
                h('f7c17f000000');r('e9','n_wait_test')
                L('p_medium');h('4183bf'+d(D+0x3638)+'10');r('0f86','o_short')
                h('f7c1ff000000');r('e9','n_wait_test')
                L('o_short')
                h('4183bf'+d(D+0x3638)+'01');r('0f86','n_light')
                h('f7c1ff010000');r('e9','n_wait_test')
                L('n_light');h('f7c1ff070000')
                L('n_wait_test');r('0f85','j_nv_check')
                h('81f900001000');r('0f84','j_nv_check')
                h('498b87'+d(CTX)+'48ff80'+d(waits));r('e8','j_suspend')
                L('j_nv_check')
            if k in ('nv_err','nv_completion'):
                if k=='nv_err':h('41c787'+d(D+192)+d(0x80000009)+'c785c000000009000080')
                if k=='nv_completion':h('8b07 8985e0000000')
                h('85db');r('0f84','j_admin_'+k)
                h('8d4bff 410fb38f'+d(ACTIVE)+'410fb38f'+d(INFLIGHT)+'410fb38f'+d(OTHER))
                L('j_admin_'+k)
        def r(self,op,k):
            if self.live:r(op,'j_'+k)
        def h(self,s):
            if not self.live:return
            if s.endswith('66894702 c3'):s=s[:-2]+'4189450c c3'
            h(s.replace('663b85c4000000','66413b450c'))
            if s.endswith('418984dc00100000'):
                h('85db');r('0f84','j_alone')
                busy(True)
                h('498b8f'+d(INFLIGHT)+'490b8f'+d(INFLIGHT+8));r('0f84','j_check_pair')
                h('498b8f'+d(OTHER)+'490b8f'+d(OTHER+8));r('0f84','j_check_pair')
                h('49ff87'+d(TOGETHER))
                L('j_check_pair')
                h('498b8f'+d(ACTIVE)+'498b97'+d(ACTIVE+8)+'418b87'+d(CURRENT))
                h('83f840');r('0f83','u_other_high')
                h('480fb3c1');r('e9','u_overlap')
                L('u_other_high');h('480fb3c2')
                L('u_overlap');h('4809d1');r('0f84','j_yield_test')
                h('49ff87'+d(OVERLAP))
                L('j_yield_test')
                h('4183bf'+d(OWNER)+'00');r('0f85','j_alone')
                h('41f6450c3f');r('0f85','j_alone')
                r('e8','j_suspend')
                L('j_alone')
    try:storage38.emit(Pair(),MM)
    except Stop:pass
