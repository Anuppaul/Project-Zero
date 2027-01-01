"""Q35 controller bootstrap, admin negotiation and per-slot completion paths."""
from native43j import d,q,D,MM,storage38,FIRST

SLOTS=8
CONTROLLERS=(D+0x140000,D+0x160000)
REGIONS=(MM,MM+0x200000)
LIMIT,SECOND,INFLIGHT,OTHER,TOGETHER=D+0x3600,D+0x3608,D+0x3610,D+0x3618,D+0x3620
ACTIVE,OVERLAP,OWNER=D+0x3408,D+0x3410,D+0x3400

def discover(a):
    h,r,L=a.h,a.r,a.l
    def fail(cc):r('0f'+cc,'j_bad')
    h('41c787'+d(SECOND)+d(0)+'41c787'+d(LIMIT)+d(SLOTS))
    for idx,base in enumerate(CONTROLLERS):
        tag='j_pci'+str(idx)
        h('498daf'+d(base)+'498db7'+d(0x192100)+'418b8f'+d(0x192008))
        h('ffc9 81f9ff000000');fail('87')
        h('ffc1')
        L(tag);h('813e'+d(0x80005800+idx*0x800));r('0f84',tag+'ok')
        h('4883c62c ffc9');r('0f85',tag)
        r('e9','j_single' if idx else 'j_bad')
        L(tag+'ok');h('817e04'+d(0x00101b36));fail('85')
        h('8b4608 c1e808 3d02080100');fail('85')
        h('8b460c 83e006 83f806');fail('85')
        h('f7461000007f00');fail('85')
        h('488b4614 89c2 81e2ff3f0000 83fa04');fail('85')
        h('4889c2 48c1ea20 85d2');fail('84')
        h('81fa00010000');fail('83')
        h('4883e0f0 48894520')
    h('493b87'+d(CONTROLLERS[0]+32));fail('84')
    h('41c787'+d(SECOND)+d(1))
    L('j_single')
    for idx,base in enumerate(CONTROLLERS):
        if idx:
            h('4183bf'+d(SECOND)+'00');r('0f84','j_initialized')
        h('498daf'+d(base));r('e8','m_init'+str(idx))
        h('85c0');fail('85')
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
        h('48b8'+(eui^mirror).to_bytes(8,'big').hex()+'48398578900000');bad()
        h('48b8'+q(n-33-FIRST+8 if mirror else n)+'48398500900000');bad()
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
                for off in (0,8):
                    h('48b8'+serial[off:off+8].hex()+'483985'+d(0x9004+off));bad()
                s='81bd1490000020202020'
            elif s.startswith('488dbd0c900000'):s='31c0'
            elif '49898700d41200' in s:
                s=s.replace('49898700d41200','498987'+d(0x12d408+8*index))
            elif s.startswith('488dbd00500000'):
                # Admin and eight I/O pairs. No queue recycling before RDY=0.
                s='488dbd00500000 31c0 b9'+d(0x12000//8)+' f348ab 488dbd00020000 b9'+d((SLOTS+1)*2)+' f348ab'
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
    new(9);h('c7472807000000 c7472c07000700');issue()
    h('8b85e0000000 0fb7d0 c1e810 39d0 0f47c2 ffc0')
    h('413b87'+d(LIMIT)+'410f4787'+d(LIMIT)+'418987'+d(LIMIT)+'83f802');bad('82')
    h('c785c000000005000000')
    for qid in range(1,SLOTS+1):
        h('4183bf'+d(LIMIT)+'%02x'%qid);r('0f82',tag+'online')
        h('c785'+d(0x208+qid*16)+d(1))
        for op,at,flags in ((5,0x6000,1),(1,0x5000,(qid<<16)|1)):
            new(op)
            h('488d85'+d(at+8192*qid)+'48894718 c74728'+d(0xf0000+qid)+'c7472c'+d(flags))
            issue()
    L(tag+'online');h('c785c000000009000000 ff85d8000000 31c0 c3')
    L(tag+'nv_fail');h('818dc000000000000080 ff85dc000000 6afb58 c3')

def queue(a,lane,waits):
    h,r,L=a.h,a.r,a.l
    def busy(setbit):
        # Track commands doorbelled and not yet reaped. Keep separate masks
        # so a caller can distinguish overlapping controllers from queues.
        for addr in [ACTIVE,INFLIGHT,OTHER]:
            if addr==INFLIGHT:
                h('49ba'+q(REGIONS[1])+'4d39d4');r('0f84','j_second_'+str(setbit))
            op='09' if setbit else '21'
            mask=(1<<lane) if setbit else 0xffffffff^(1<<lane)
            h('4181'+('8f' if op=='09' else 'a7')+d(addr)+d(mask))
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
                h('f7c1ff070000');r('0f85','j_nv_check')
                h('81f900001000');r('0f84','j_nv_check')
                h('49ff87'+d(waits));r('e8','j_suspend')
                L('j_nv_check')
            if k in ('nv_err','nv_completion'):
                if k=='nv_err':h('41c787'+d(D+192)+d(0x80000009)+'c785c000000009000080')
                if k=='nv_completion':h('8b07 8985e0000000')
                if k=='nv_err':busy(False)
                else:h('4181a7'+d(ACTIVE)+d(0xffffffff^(1<<lane))+'4181a7'+d(INFLIGHT)+d(0xffffffff^(1<<lane))+'4181a7'+d(OTHER)+d(0xffffffff^(1<<lane)))
        def r(self,op,k):
            if self.live:r(op,'j_'+k)
        def h(self,s):
            if not self.live:return
            if s.endswith('66894702 c3'):s=s[:-2]+'4189450c c3'
            h(s.replace('663b85c4000000','66413b450c'))
            if s.endswith('418984dc00100000'):
                h('85db');r('0f84','j_alone')
                busy(True)
                h('4183bf'+d(INFLIGHT)+'00');r('0f84','j_check_pair')
                h('4183bf'+d(OTHER)+'00');r('0f84','j_check_pair')
                h('49ff87'+d(TOGETHER))
                L('j_check_pair')
                h('4181bf'+d(ACTIVE)+d(1<<lane));r('0f84','j_yield_test')
                h('49ff87'+d(OVERLAP))
                L('j_yield_test')
                h('4183bf'+d(OWNER)+'00');r('0f85','j_alone')
                h('41f6450c3f');r('0f85','j_alone')
                r('e8','j_suspend')
                L('j_alone')
    try:storage38.emit(Pair(),MM)
    except Stop:pass
