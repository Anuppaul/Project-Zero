"""R43-M. Direct x86-64 resident storage and elastic file workers and paired NVMe controllers."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os43j'))
from native43j import *
HERE=Path(__file__).resolve().parent
from devices43m import SLOTS,LIMIT,SECOND,INFLIGHT,OTHER,TOGETHER,CONTROLLERS,REGIONS,discover,admin,queue
from runs43m import paths,prepare,locations,write_runs,unlink
SIZE=(1<<64)-1
STRAND=0x80000
JOB=D+0x3000
STATUS,HOST_SP,WORK_SP,SLICES,BUDGET,CANCEL,PROGRESS,BOUND,WAITS,SERIAL,FINISHED=range(JOB,JOB+11*8,8)
DRAFT=JOB+256
STACK_TOP=D+STRAND
assert STACK_TOP+STRAND<=abi.LIMIT and BLOCK+65536<STACK_TOP
# Directory, current root and controller are shared. Each worker has its own
# request, buffers, continuation, expected command ID, and result record.
OWNER,ACTIVE,OVERLAP,DUAL,CONFLICT=D+0x3400,D+0x3408,D+0x3410,D+0x3418,D+0x3420
OPEN_ROW,OPEN_RECORD=D+0x3430,D+0x3500
SLICE=32
PUSH='50 51 52 53 55 56 57 4150 4151 4152 4153 4154 4155 4156'
POP='415e 415d 415c 415b 415a 4159 4158 5f 5e 5d 5b 5a 59 58'

BG,LIVECOUNT,PEAK,LEASES,RETURNS,PLAN,FULLPOOL,FAULTS,READY=D+0x3630,D+0x3638,D+0x3640,D+0x3648,D+0x3650,D+0x3658,D+0x3660,D+0x3668,D+0x3670
def delta(slot):return STRAND+(slot-1)*0x1a000 if slot else 0
def buffer(slot):return D+delta(slot)+0x6000 if slot else BUF
def prefix(slot):return 'lane'+str(slot+1)+'_' if slot else 'j_'
assert D+delta(SLOTS-1)+0x1a000<=CONTROLLERS[0]<CONTROLLERS[1]<=abi.LIMIT-0x17000

class Peer:
    """Bind private branch sites to each slot at image layout time."""
    def __init__(self,a,slot):self.a,self.tag=a,prefix(slot)
    @property
    def labels(self):return self.a.labels
    def l(self,k):self.a.l(self.tag+k[2:] if k.startswith('j_') else k)
    def h(self,s):self.a.h(s)
    @property
    def raw(self):return self.a.raw
    def r(self,op,k):self.a.r(op,self.tag+k[2:] if k.startswith('j_') else k)

def pool(a):
    # Dispatch B/H from the trusted shell to the first available hardware
    # queue pair. Polling drains one terminal record at a time.
    h,r,L=a.h,a.r,a.l
    def eq(x,k):h('4181bf'+d(x)+d(k))
    def op(cc,k):r('0f'+cc,k)
    L('m_pool')
    h('9c fa fc 53 55 4154 4155 4156 8b85d8000000')
    h('83f830');op('84','m_poll')
    h('83f831');op('84','m_cancel')
    h('83f82f');op('87','j_busy')
    eq(STATUS,0);op('85','j_busy')
    eq(MOUNT,1);op('85','j_bad_pool')
    for t in range(1,SLOTS):
        eq(LIMIT,t+1);op('82','m_full')
        eq(STATUS+delta(t),0);op('84',prefix(t)+'enqueue')
    L('m_full');h('49ff87'+d(FULLPOOL));r('e9','j_busy')
    L('j_bad_pool');h('6afb58');r('e9','j_answer')
    L('m_cancel')
    for t in range(1,SLOTS):
        eq(STATUS+delta(t),1);op('82','m_next'+str(t))
        eq(STATUS+delta(t),2);op('87','m_next'+str(t))
        eq(STAGE+delta(t),21);op('83','m_next'+str(t))
        eq(CANCEL+delta(t),0);op('84',prefix(t)+'cancel')
        L('m_next'+str(t))
    r('e9','j_busy')
    L('m_poll');h('31c9 31d2')
    for t in range(1,SLOTS):
        off=delta(t)
        eq(STATUS+off,3);op('84',prefix(t)+'observe')
        eq(STATUS+off,0);op('84','m_skip'+str(t))
        h('41038f'+d(PROGRESS+off)+'410397'+d(BOUND+off))
        L('m_skip'+str(t))
    h('898df40b0000 8995f80b0000 418b87'+d(BG)+'8985f00b0000 85c0');op('84','j_busy')
    r('e9','j_pending')
    # Idle slots are skipped by the ready mask. Each call preserves flags
    # and registers across cooperative suspension.
    L('m_schedule');h('9c')
    for t in list(range(1,SLOTS))+[0]:
        h('41f787'+d(READY)+d(1<<t));op('84','m_idle'+str(t))
        r('e8',prefix(t)+'tick');L('m_idle'+str(t))
    h('9d c3')

def emit(a,n,eui,pair,lane=0):
    shift=delta(lane)
    STAGE,OP,NS,LBA,LEFT,KIND,ADDR,CHUNK,RESULT,INSERT,ROW,OFFSET,PAGE,POS,NUM,INDEX,FREE,DESIRED,START,NEED,OLD,SRC,DST,BAD,HEALTH,TOTAL,SCAN,HEADER=(
        STATE+shift+8*k for k in range(1,30) if k!=10)
    CHAIN=STATE+shift+288
    NEXT,HASH=CHAIN+64,CHAIN+96
    IN=D+shift+0x2000
    OUT,NAME=IN+512,IN+256
    BUF=buffer(lane)
    CHECK,BLOCK=BUF+4096,BUF+8192
    STATUS,HOST_SP,WORK_SP,SLICES,BUDGET,CANCEL,PROGRESS,BOUND,WAITS,SERIAL,FINISHED=range(JOB+shift,JOB+shift+11*8,8)
    DRAFT=JOB+shift+256
    LENGTH,PRE,SPARSE,WRITTEN,FOUND,BASE,WITHIN,OLDPRE,RESERVED=range(JOB+shift+96,JOB+shift+168,8)
    others=[delta(s) for s in range(SLOTS) if s!=lane]
    PENDING=BG
    top=D+shift+0x1a000 if lane else STACK_TOP
    assert BLOCK+0x10000<=top
    def wide(x):h('498b87'+d(x))
    def store64(x):h('498987'+d(x))
    def read_length():
        h('8b4308 833b02');r('0f85','j_length32')
        h('488b4370')
        lab('length32');h('c3')
    h,L,r=a.h,a.l,a.r
    def c(k):r('e8','j_'+k)
    def go(k):r('e9','j_'+k)
    def lab(k):L('j_'+k)
    def br(cc,k='bad'):r('0f'+cc,'j_'+k)
    def call(k):c(k);h('85c0');br('85')
    def val(x,v):h('41c787'+d(x)+d(v))
    def load(x):h('418b87'+d(x))
    def save(x):h('418987'+d(x))
    def eq(x,k):h('4181bf'+d(x)+d(k))
    def src(x):
        if isinstance(x,int):h('498db7'+d(x))
        else:r('488d35','j_'+x)
    def dst(x):h('498dbf'+d(x))
    def cp(x,y,k):src(x);dst(y);h('b9'+d(k)+'f3a4')
    def clear(x,k):dst(x);h('31c0 b9'+d(k//8)+'f348ab')
    def same(x,y,k,fail='bad'):src(x);dst(y);h('b9'+d(k)+'f3a6');br('85',fail)
    def digest(x,length,y):
        h('498d8f'+d(x)+'ba'+d(length)+'4d8d87'+d(y));r('e8','n_sha256')
    def ok():h('31c0 c3')
    def phase(k):val(STAGE,k)
    def transfer(ns,lba,size,at,write=False,soft=False):
        val(NS,ns)
        if isinstance(lba,tuple):
            load(lba[0]);h('05'+d(FIRST if ns==1 else 8));br('82');save(LBA)
        else:val(LBA,lba)
        val(LEFT,size);val(KIND,1 if write else 2)
        h('498d87'+d(at)+'498987'+d(ADDR))
        (c if soft else call)('io')
    # Dispatch after desktop capability, task identity, generation and CR3 checks.
    if not lane:
        sites=[idx for idx,(_,k) in enumerate(a.fix) if k=='desktop_file']
        assert len(sites)==1
        pos,_=a.fix[sites[0]]
        a.fix[sites[0]]=pos,'j_dispatch'
    lab('dispatch')
    if not lane:
        for usage,scan in ((75,0x149),(78,0x151)):
            at=len(a.raw)+a.labels['usage38']-a.labels['j_dispatch']+usage*2
            assert a.raw[at:at+2]==bytes(2)
            struct.pack_into('<H',a.raw,at,scan)
        h('83bdd800000020');r('0f82','desktop_file')
        h('83bdd80000002e');r('0f83','m_pool')
    h('9c fa fc 53 55 4154 4155 4156')
    h('8b85d8000000')
    if lane:
        lab('observe')
        val(STATUS,0)
        h('41ff8f'+d(BG));load(BG);h('8985f00b0000')
        clear(DRAFT,200);clear(IN,1024);clear(BUF,3*4096)
        load(RESULT);go('answer')
    else:
        h('83f82c');br('84','poll')
        h('83f82d');br('84','cancel')
        h('83f82b');br('87','busy')
        eq(STATUS,0);br('85','busy')
        eq(PENDING,0);br('84','available')
        for op in (34,36,37,38,41):
            h('83f8%02x'%op);br('84','available')
        go('busy')
        lab('available');h('83f821');br('85','enqueue')
        clear(OUT,480);c('unmount');save(RESULT);go('reply')
    lab('busy');h('6af058');go('answer')
    lab('cancel')
    eq(STATUS,0);br('84','busy')
    eq(STATUS,3);br('83','busy')
    load(OP);h('83e824 83f802');br('86','can_cancel')
    eq(OP,41);br('85','busy')
    lab('can_cancel');eq(STAGE,21);br('83','busy')
    val(CANCEL,1);h('31c0');go('answer')
    lab('enqueue')
    # Copy the draft once. Subsequent task and focus changes cannot change
    # the in-flight request. Retain the original for recoverable errors.
    h('488db500010000');dst(DRAFT);h('b918000000 f348a5')
    h('488b85b0000000 498987'+d(DRAFT+192))
    h('488db500010000');dst(IN+256);h('b918000000 f348a5')
    h('488db5200e0000');dst(IN);h('b908000000 f348a5')
    h('8b8590000000');save(IN+64)
    h('8b85d8000000');save(OP)
    if lane:
        h('41ff87'+d(BG)+'418b87'+d(BG)+'8985f00b0000')
        load(OP)
        h('83f82e');br('85','bg_resize')
        val(OP,41);go('arguments')
        lab('bg_resize');val(OP,38);go('arguments')
    h('83f825');br('85','arguments')
    h('83bdf000000001');br('85','arguments')
    h('41d1af'+d(IN+64));cp(NAME+128,NAME,64)
    lab('arguments')
    val(RESERVED,0);clear(DST,8);clear(ROW,8);clear(OFFSET,8)
    val(CANCEL,0);val(PROGRESS,0);val(BOUND,0);val(STAGE,1)
    clear(SLICES,8);clear(WAITS,8)
    h('49ff87'+d(SERIAL));val(STATUS,1)
    h('41818f'+d(READY)+d(1<<lane)+'49ff87'+d(LEASES)+'41ff87'+d(LIVECOUNT))
    load(LIVECOUNT);h('413b87'+d(PEAK));br('86','pending');save(PEAK)
    lab('pending');h('6a0158');go('answer')
    lab('poll')
    eq(STATUS,0);br('84','busy')
    load(PROGRESS);h('8985140e0000')
    load(BOUND);h('8985180e0000')
    eq(STATUS,3);br('85','pending')
    h('83bd8000000015');br('84','consume')
    # Completed while another panel or a client owns focus. Hold the reply.
    h('6a0258');go('answer')
    lab('consume');val(STATUS,0)
    eq(RESULT,0);br('84','reply')
    src(DRAFT);h('488dbd00010000 b918000000 f348a5')
    h('498b87'+d(DRAFT+192)+'488985b0000000')
    load(IN+64);eq(OP,37);br('85','length')
    h('83bdf000000001');br('85','length')
    h('01c0')
    lab('length');h('898590000000');go('result')
    lab('reply')
    src(OUT);h('488dbd200e0000 b93c000000 f348a5')
    lab('result');clear(DRAFT,200);load(RESULT)
    lab('answer');h('4898 415e 415d 415c 5d 5b 9d');r('e9','pool_return')

    # No dispatch ticket crosses a yield. Only the BSP runs this hook, after
    # the application slice and AP join. The stack is supervisor-only.
    lab('tick');h('9c fa fc')
    eq(OWNER,0);br('84','no_owner')
    eq(OWNER,lane+1);br('85','idle')
    lab('no_owner')
    eq(PLAN,0);br('84','can_run')
    eq(PLAN,lane+1);br('85','idle')
    lab('can_run')
    eq(STATUS,1);br('82','idle')
    eq(STATUS,2);br('87','idle')
    h(PUSH+' 0f20d8 50 4989a7'+d(HOST_SP))
    h('498d87'+d(0x123000)+'0f22d8 49ff87'+d(SLICES))
    # A smaller grant when the operator leaves Files keeps foreground
    # dispatch frequent. Verified reads need no flush or readback.
    eq(LIVECOUNT,2);br('82','solo')
    h('49ff87'+d(DUAL))
    lab('solo');val(BUDGET,12)
    eq(abi.M+128,21);br('85','grant')
    val(BUDGET,SLICE);eq(OP,36);br('85','grant')
    val(BUDGET,64)
    lab('grant');eq(STATUS,2);br('84','resume')
    val(STATUS,2);h('498da7'+d(top)+'498daf'+d(D))
    c('serve');save(RESULT)
    val(OWNER,0);val(PLAN,0);val(RESERVED,0)
    h('4181a7'+d(READY)+d(~(1<<lane))+'41ff8f'+d(LIVECOUNT)+'49ff87'+d(RETURNS))
    h('49ff87'+d(FINISHED));val(STATUS,3);go('park')
    lab('suspend')
    h('9c '+PUSH+' 4989a7'+d(WORK_SP))
    lab('park')
    h('498ba7'+d(HOST_SP)+'58 0f22d8 '+POP)
    lab('idle');h('9d c3')
    lab('resume');h('498ba7'+d(WORK_SP)+POP+' 9d c3')
    lab('cancelled');h('6a8358 c3')
    lab('bad');h('6afb58 c3')
    lab('serve')
    clear(OUT,480)
    eq(OP,32);br('84','mount')
    eq(OP,33);br('84','unmount')
    eq(MOUNT,1);br('85')
    call('root_check')
    eq(OP,34);br('84','list')
    same(GEN,IN,8,'changed')
    go('ops')
    lab('changed')
    # A copy into an earlier free row can shift the visible index while
    # someone is editing. Rebind only the exact unchanged open record.
    eq(OP,37);br('85','stale')
    val(IN+8,0);dst(ENT)
    lab('rebind')
    h('493bbf'+d(OPEN_ROW));br('84','pinned')
    h('833f00');br('84','skip_pin')
    h('807f1040');br('84','skip_pin')
    h('41ff87'+d(IN+8))
    lab('skip_pin')
    h('4881c780000000 498d87'+d(END)+'4839c7');br('82','rebind')
    go('stale')
    lab('pinned')
    src(OPEN_RECORD);h('6a1059 f348a7');br('85','stale')
    go('ops')
    lab('stale');h('6a8c58 c3')
    lab('conflict');h('49ff87'+d(CONFLICT)+'6af058 c3')
    lab('unmount')
    val(MOUNT,0);clear(M,SLOT);clear(TMP,SLOT);clear(BUF,3*4096);clear(ROOT,288);clear(IN,512)
    clear(OPEN_ROW,8);clear(OPEN_RECORD,128)
    ok()
    lab('mount')
    val(MOUNT,0)
    if not lane:
        phase(2)
        eq(0x192028,256);br('85')
        phase(3);discover(a)
    else:go('bad')
    phase(5)
    for key,at in [('front',1),('rear',n-33)]:
        transfer(1,at,16896,TMP);digest(TMP,16896,HASH);same(key,HASH,32)
    transfer(1,100000,512,TMP)
    # At minimum capacity the locked boot and volume claims are identical.
    # Use the single signed boot literal, retaining the full sector comparison.
    if n==i.H.MIN:
        r('488d35','disk42_claim');dst(TMP);h('b9'+d(512)+'f3a6');br('85')
    else:same('claim',TMP,512)
    phase(6);call('spent')
    cp('prefix',CHAIN,8);cp(NV+16,CHAIN+8,32);cp('suffix',CHAIN+40,56)
    digest(CHAIN,96,HASH)
    transfer(2,0,512,TMP)
    h('48b8'+b'PZCOPY4I'.hex()+'493987'+d(TMP));br('85')
    same(HASH,TMP+8,32)
    phase(7);call('read');cp(NV+16,ROOT,32)
    val(MASK,0)
    for ns in (1,2):
        for index in range(2):
            nxt='skip_'+str(ns)+str(index)
            transfer(ns,(FIRST if ns==1 else 8)+index*STRIDE,SLOT,TMP,soft=True)
            h('85c0');br('85',nxt)
            cp(TMP,CHAIN,32);digest(TMP,SLOT,CHAIN+32);digest(CHAIN,64,NEXT)
            same(NEXT,ROOT,32,nxt)
            same('stamp',TMP+32,8,'check_wide_'+str(ns)+str(index))
            go('version_'+str(ns)+str(index))
            lab('check_wide_'+str(ns)+str(index));same('stamp64',TMP+32,8,'ext_'+str(ns)+str(index))
            go('version_'+str(ns)+str(index))
            lab('ext_'+str(ns)+str(index));same('stamp_m',TMP+32,8,nxt)
            lab('version_'+str(ns)+str(index));same('identity',TMP+56,24)
            load(TMP+40);h('ffc8 83e001 83f8%02x'%index);br('85')
            cp(TMP,M,SLOT);h('41838f'+d(MASK)+'%02x'%ns)
            lab(nxt)
    phase(8);eq(D+0xc0,9);br('85');eq(MASK,0);br('84')
    load(QUOTA);h('3d'+d(i.capacity(n)));br('87')
    h('413b87'+d(USED));br('82')
    val(MOUNT,1);val(IN+8,0);go('list')
    lab('root_check');call('read');same(ROOT,NV+16,32);ok()
    for key,packet,length in [('read',i.NV['READ'],53),('spent',i.g.READ,53),('extend',i.NV['EXTEND'],19)]:
        lab(key);h('9c fa 53 56 57 4154 fc 41bc'+d(length))
        cp('wire_'+key,NV,len(packet))
        if key=='extend':cp(CHAIN+32,NV+len(packet),32)
        src(NV);h('ba'+d(65 if key=='extend' else 35));r('e9','tis_submit')
        lab('wire_'+key);a.raw.extend(packet)
    # No disk-supplied DMA addresses. Transfer at most one aligned page per
    # request. Every write includes an explicit flush and separate readback.
    lab('io')
    load(NS);h('ffc8 83f801');br('87')
    load(LEFT);h('85c0');br('84')
    h('a9ff010000');br('85')
    h('c1e809 410387'+d(LBA));br('82')
    eq(NS,2);br('84','second')
    h('3d'+d(n));br('87')
    eq(KIND,2);br('84','io_ready')
    h('3d'+d(n-33));br('87')
    eq(LBA,FIRST);br('82')
    go('io_ready')
    lab('second')
    h('3d'+d(n-33-FIRST+8));br('87')
    eq(KIND,2);br('84','io_ready')
    eq(LBA,8);br('82')
    lab('io_ready');eq(D+0xc0,9);br('85')
    h('49bc'+q(MM))
    lab('batch')
    load(LEFT);h('b900100000 39c8 0f47c1');save(CHUNK)
    load(KIND);c('request')
    h('85c0');br('85')
    eq(KIND,2);br('84','advance')
    h('31c0');call('request')
    h('b802000000');call('request')
    h('498bb7'+d(ADDR));dst(CHECK);h('418b8f'+d(CHUNK)+'f3a6');br('85')
    lab('advance')
    load(CHUNK);h('490187'+d(ADDR)+'412987'+d(LEFT));br('84','complete')
    h('c1e809 410187'+d(LBA));go('batch')
    lab('complete');ok()
    lab('request')
    eq(D+0xc0,9);br('85')
    # Both controllers expose NS1 in the dual profile. In the original
    # deployment the mirror uses NS2 on the primary controller.
    h('498daf'+d(CONTROLLERS[0])+'49bc'+q(REGIONS[0]))
    eq(NS,2);br('85','selected')
    eq(SECOND,0);br('84','selected')
    h('498daf'+d(CONTROLLERS[1])+'49bc'+q(REGIONS[1]))
    lab('selected')
    h('bb'+d(lane+1));c('nv_new')
    load(NS);eq(SECOND,0);br('84','ns_ready')
    h('6a0158')
    lab('ns_ready');h('894704 803f00');br('84','submit')
    h('498b87'+d(ADDR)+'803f02');br('85','prp')
    eq(KIND,1);br('85','prp')
    h('498d87'+d(CHECK))
    lab('prp');h('48894718')
    load(LBA);h('894728')
    load(CHUNK);h('c1e809 ffc8 894730')
    lab('submit');go('nv_submit')
    queue(a,lane,WAITS)
    # The manager supplies only a generation, visible index, range and bytes.
    # Pointers and extents are always derived in the supervisor.
    def row():h('498b9f'+d(ROW))
    def hold(x):h('49899f'+d(x))
    def first(label):h('498d9f'+d(ENT));lab(label)
    def advance(label):
        h('4881c380000000 498d87'+d(END)+'4839c3');br('82',label)
    def setname():src(NAME);h('488d7b10 b908000000 f348a5')
    def clearrow():h('4889df 31c0 b910000000 f348ab')
    def byte(p,k):h('4180bf'+d(p)+'%02x'%k)
    lab('ops')
    eq(OP,34);br('84','list')
    eq(OP,43);br('84','grow')
    eq(OP,42);br('84','scrub')
    call('locate')
    row()
    for ix,off in enumerate(others):
        eq(JOB+off+160,1);br('85','independent'+str(ix))
        h('493b9f'+d(STATE+12*8+off));br('84','conflict')
        lab('independent'+str(ix))
    for k,key in [(35,'create'),(36,'open'),(37,'edit'),(38,'resize'),(39,'rename'),(40,'delete'),(41,'copy')]:
        eq(OP,k);br('84',key)
    go('bad')
    lab('locate')
    clear(ROW,8);clear(FREE,8)
    val(NUM,0);first('find_loop')
    h('833b00');br('85','live')
    h('4983bf'+d(FREE)+'00');br('85','find_next')
    for ix,off in enumerate(others):
        eq(JOB+off+160,1);br('85','unclaimed'+str(ix))
        h('493b9f'+d(STATE+24*8+off));br('84','find_next')
        lab('unclaimed'+str(ix))
    hold(FREE);load(NUM);save(INSERT);go('find_next')
    lab('live')
    h('807b1040');br('84','find_next')
    load(NUM);h('413b87'+d(IN+8));br('85','not_target')
    hold(ROW)
    lab('not_target');h('41ff87'+d(NUM))
    lab('find_next');advance('find_loop')
    eq(OP,35);br('84','located')
    h('4983bf'+d(ROW)+'00');br('84')
    lab('located');ok()

    lab('list')
    clear(OUT,480);cp(GEN,OUT,8);cp(QUOTA,OUT+16,8);cp(MASK,OUT+24,4)
    load(IN+8);h('3dff030000');br('87')
    save(OUT+8);h('83e805');br('83','window')
    h('31c0')
    lab('window');save(INDEX)
    val(NUM,0);first('next_item')
    h('833b00');br('84','skip_item')
    h('807b1040');br('84','skip_item')
    load(NUM);h('413b87'+d(IN+8));br('85','not_current')
    c('length_of');store64(OUT+32)
    lab('not_current')
    load(NUM);h('41ff87'+d(NUM)+'412b87'+d(INDEX)+'83f806');br('83','skip_item')
    h('6bc048');dst(OUT+48);h('4801c7');c('length_of');h('48ab 488d7310 b940000000 f3a4')
    lab('skip_item');advance('next_item')
    load(NUM);save(OUT+28)
    eq(IN+8,0);br('84','listed')
    h('413b87'+d(IN+8));br('86')
    lab('listed');phase(9);ok()

    lab('validate_name')
    load(IN+64);h('ffc8 83f83e');br('87','invalid')
    byte(NAME,0x40);br('84','invalid')
    byte(NAME,0x2e);br('84','invalid')
    src(NAME);h('418b8f'+d(IN+64))
    lab('char');h('ac 3c20');br('82','invalid')
    for code in ('2f','5c','7f'):
        h('3c'+code);br('84','invalid')
    h('ffc9');br('85','char')
    h('4889f7 b940000000 412b8f'+d(IN+64)+'31c0 f3aa')
    for ix,off in enumerate(others):
        skip='free_name'+str(ix)
        eq(JOB+off+160,1);br('85',skip)
        eq(STATE+16+off,41);br('85',skip)
        same(NAME,D+off+0x2100,64,skip);go('duplicate')
        lab(skip)
    first('unique')
    h('833b00');br('84','unique_next')
    src(NAME);h('488d7b10 b908000000 f348a7');br('84','duplicate')
    lab('unique_next');advance('unique');ok()
    for k,value in [('invalid',-22),('duplicate',-17),('full',-28)]:
        lab(k);h('48c7c0'+d(value)+'c3')
    def validname():
        c('validate_name');h('85c0');br('85','return')
    lab('rename');validname();row();val(MOUNT,0);setname();go('commit')
    lab('delete');val(MOUNT,0);row();h('8b430c 412987'+d(USED));br('82')
    unlink(a);clearrow();val(IN+8,0);go('commit')
    lab('grow')
    eq(IN+44,0);br('85','invalid')
    load(IN+40);h('413b87'+d(QUOTA));br('86','invalid')
    h('3d'+d(i.capacity(n)));br('87','invalid')
    val(MOUNT,0);save(QUOTA);go('commit')

    lab('length_of');read_length()
    lab('create');validname();clear(ROW,8);clear(DESIRED,8);go('free_record')
    lab('copy');validname();row();c('length_of');store64(DESIRED)
    lab('free_record');h('498b9f'+d(FREE)+'4885db');br('84','full')
    hold(DST);load(INSERT);save(IN+8);go('allocate')
    lab('resize')
    wide(IN+40);store64(DESIRED);go('reuse')
    lab('range')
    row();c('length_of');store64(LENGTH)
    wide(IN+40);h('a93f000000');br('85')
    h('493b87'+d(LENGTH));br('87')
    store64(OFFSET);ok()
    lab('open');call('range')
    cp(GEN,OUT,8);cp(IN+8,OUT+8,4);cp(OFFSET,OUT+40,8)
    wide(LENGTH);store64(OUT+32)
    h('492b87'+d(OFFSET)+'b940000000 4839c8 480f47c1');save(OUT+12)
    h('488d7310');dst(OUT+256);h('b908000000 f348a5')
    val(NEED,0);c('fetch');h('85c0');br('85','return')
    row();hold(OPEN_ROW);h('4889de');dst(OPEN_RECORD);h('6a1059 f348a5')
    ok()
    lab('edit');call('range')
    load(IN+64);h('3d40000000');br('87','invalid')
    h('490387'+d(OFFSET));br('82','invalid')
    store64(DESIRED);wide(OFFSET);h('4883c040');br('82','reuse')
    h('493b87'+d(LENGTH));br('83','reuse')
    wide(LENGTH);store64(DESIRED)
    lab('reuse');row();hold(DST)
    lab('allocate')
    # Dense files keep their R43-I encoding. A wide file keeps the old
    # contiguous prefix and adds authenticated records only for touched holes.
    val(SPARSE,0);val(PRE,0)
    row();h('4885db');br('84','dense')
    h('8b430c 833b02');br('85','from_dense')
    h('8b4378');save(PRE)
    h('48c1e00c 493b87'+d(DESIRED));br('82','sparse')
    go('size_check')
    lab('from_dense');save(PRE)
    lab('size_check');wide(DESIRED);h('48c1e820');br('85','sparse')
    lab('dense')
    wide(DESIRED);h('4883f801 4883d000 4805ff0f0000 48c1e80c');save(NEED)
    go('search_space')
    lab('sparse')
    val(SPARSE,1)
    h('8b430c');save(NEED)
    eq(OP,37);br('85','search_space')
    load(PRE);h('48c1e00c 493b87'+d(OFFSET));br('87','search_space')
    # One extra scratch page permits insertion of a previously absent block.
    h('41ff87'+d(NEED))
    lab('search_space')
    val(PLAN,lane+1)
    prepare(a,shift,others)
    val(PLAN,0)
    val(RESERVED,1);phase(20);c('fetch');h('85c0');br('85','return')
    eq(CANCEL,0);br('85','cancelled')
    eq(MOUNT,1);br('85')
    eq(D+0xc0,9);br('85')
    val(OWNER,lane+1);phase(21);val(MOUNT,0)
    h('498b9f'+d(DST)+'8b430c 412987'+d(USED));br('82')
    unlink(a)
    eq(OP,35);br('84','new_row')
    eq(OP,41);br('85','update')
    lab('new_row');clearrow();setname()
    lab('update');h('c70301000000')
    load(START);h('894304')
    load(DESIRED);h('894308')
    h('48c7437000000000 48c7437800000000')
    eq(SPARSE,0);br('84','packed')
    same('stamp_m',M+32,8,'stamp_upgrade');go('keep_stamp')
    lab('stamp_upgrade');cp('stamp64',M+32,8)
    lab('keep_stamp')
    h('c70302000000');wide(DESIRED);h('48894370')
    load(PRE);h('894378')
    lab('packed')
    load(WRITTEN);h('89430c 410187'+d(USED));br('82')
    src(HASH);h('488d7b50 b904000000 f348a5')
    write_runs(a,shift)
    lab('commit')
    h('49ff87'+d(GEN));br('84')
    cp(ROOT,M,32);cp(ROOT,CHAIN,32);digest(M,SLOT,CHAIN+32);digest(CHAIN,64,NEXT)
    call('slot');phase(22)
    transfer(2,(HEADER,),SLOT,M,True)
    phase(23);transfer(1,(HEADER,),SLOT,M,True)
    phase(24);call('root_check')
    lab('before_publish');call('extend')
    lab('published');phase(25);call('read');same(NEXT,NV+16,32)
    cp(NEXT,ROOT,32);val(MASK,3);val(MOUNT,1)
    # A concurrent copy can fill an earlier empty row. Resolve by row address.
    for op in (35,37,38,41):
        eq(OP,op);br('84','reselect')
    go('list')
    lab('reselect');val(IN+8,0);first('reindex')
    h('493b9f'+d(DST));br('84','list')
    h('833b00');br('84','advance_index')
    h('807b1040');br('84','advance_index')
    h('41ff87'+d(IN+8));lab('advance_index');advance('reindex');go('bad')
    lab('slot')
    load(GEN);h('ffc8 83e001 69c0'+d(STRIDE));save(HEADER);ok()
    lab('return');h('c3')

    # Whole-extent SHA-256 over the padded pages, identical on disk to R43-I.
    # Two independent streaming contexts cover source and candidate. Neither
    # requires a buffer proportional to the file length.
    from crypto import IV as initial
    lab('iv');a.raw.extend(struct.pack('<8I',*initial))
    lab('feed')
    src(BUF);h('b940000000')
    lab('feed_chunk')
    h('51 4889f2 4c89f1');r('e8','nc_sha_block')
    h('59 4883c640 ffc9');br('85','feed_chunk');h('c3')
    lab('finish_hash')
    # Input page count in EAX. Every page ends on a block boundary.
    h('48c1e00f 480fc8 50')
    clear(BLOCK,64);h('41c687'+d(BLOCK)+'80 58 498987'+d(BLOCK+56))
    h('498d97'+d(BLOCK)+'4c89f1');r('e8','nc_sha_block')
    h('b908000000 4c89f6 4c89f7')
    lab('swap');h('ad 0fc8 ab ffc9');br('85','swap');h('c3')
    READHASH=STATE+shift+512
    def context(x):h('4d8db7'+d(x))
    lab('fetch')
    val(SRC,1);c('stream');h('85c0');br('84','return')
    h('83f883');br('84','return')
    eq(OP,35);br('84')
    # Only a source read or digest failure may trigger the other copy.
    eq(BAD,1);br('85')
    val(SRC,2);val(OUT+24,1);clear(OUT+64,64);go('stream')
    lab('stream')
    val(BAD,0);val(OLD,0);val(PAGE,0);val(WRITTEN,0);val(FOUND,0);val(OLDPRE,0)
    cp('iv',HASH,32);cp('iv',READHASH,32)
    row();h('4885db');br('84','step')
    h('8b430c 85c0');br('84')
    save(OLD);paths(a,shift)
    h('833b02');br('84','wide_source')
    h('833b01');br('85')
    h('8b4308 83f801 83d000 4805ff0f0000 48c1e80c 3b430c');br('85')
    save(OLDPRE);go('target')
    lab('wide_source')
    h('8b4378 85c0');br('84')
    h('3b430c');br('87')
    save(OLDPRE)
    lab('target')
    # Derive the byte address of the editable window in its physical record.
    # Prefix pages hold 4096 bytes. Suffix records have a 64-byte header.
    load(OLDPRE);h('48c1e00c 4889c1')
    wide(OFFSET);h('4839c8');br('82','prefix_target')
    h('4829c8 31d2 be c00f0000 48f7f6 480fafc6 4801c8')
    store64(BASE);h('8d4240');save(WITHIN);go('step')
    lab('prefix_target')
    h('4889c2 4881e000f0ffff');store64(BASE);h('89d0 25ff0f0000');save(WITHIN)
    lab('step')
    eq(CANCEL,0);br('85','cancelled')
    load(OLD);h('413b87'+d(NEED)+'410f4287'+d(NEED));save(BOUND)
    load(PAGE);save(PROGRESS)
    load(PAGE);h('413b87'+d(OLD));br('83','source_end')
    locations(a,shift,False);h('c1e003 05'+d(DATA));save(POS)
    val(BAD,1)
    eq(SRC,1);br('85','read_copy')
    transfer(1,(POS,),4096,BUF);go('page_in')
    lab('read_copy');transfer(2,(POS,),4096,BUF)
    lab('page_in')
    val(BAD,0);context(READHASH);c('feed')
    eq(OP,42);br('84','healing')
    load(PAGE);h('413b87'+d(OLDPRE));br('83','record')
    h('48c1e00c');go('mapped')
    lab('record')
    # A truncated suffix cannot leak old bytes after a subsequent grow.
    wide(BUF)
    eq(OP,36);br('84','mapped')
    eq(SPARSE,0);br('84','more')
    h('493b87'+d(DESIRED));br('83','more')
    h('4889c2');wide(DESIRED);h('4829d0 483dc00f0000');br('83','keep')
    h('8d7840 4c01ff 4881c7'+d(BUF)+'b9c00f0000 29c1 31c0 f3aa')
    lab('keep');wide(BUF)
    lab('mapped')
    h('493b87'+d(BASE));br('85','elsewhere')
    val(FOUND,1);eq(OP,36);br('84','project')
    eq(OP,37);br('84','edit_page')
    lab('elsewhere');eq(OP,36);br('84','more')
    load(PAGE);h('413b87'+d(NEED));br('83','more')
    go('padding')
    lab('source_end')
    h('413b87'+d(NEED));br('83','stream_end')
    clear(BUF,4096)
    eq(SPARSE,1);br('85','new_dense')
    eq(FOUND,1);br('84','stream_end')
    wide(BASE);store64(BUF);go('edit_page')
    lab('new_dense')
    eq(OP,37);br('85','padding')
    load(PAGE);h('48c1e00c 493b87'+d(BASE));br('85','padding')
    # A dense append on a page boundary starts at byte zero.
    val(WITHIN,0)
    lab('edit_page')
    load(WITHIN);dst(BUF);h('4801c7 57 31c0 b908000000 f348ab 5f')
    src(NAME);h('418b8f'+d(IN+64)+'f3a4')
    lab('padding');eq(SPARSE,1);br('84','write_page')
    load(PAGE);h('ffc0 413b87'+d(NEED));br('85','write_page')
    h('48c1e00c 492b87'+d(DESIRED)+'89c1');dst(BUF+4096);h('4829cf 31c0 f3aa')
    lab('write_page');context(HASH);c('feed')
    load(WRITTEN);locations(a,shift,True);h('c1e003 05'+d(DATA));save(POS)
    transfer(2,(POS,),4096,BUF,True)
    transfer(1,(POS,),4096,BUF,True)
    h('41ff87'+d(WRITTEN));go('more')
    lab('project')
    load(WITHIN);src(BUF);h('4801c6');dst(OUT+64)
    h('418b8f'+d(OUT+12)+'f3a4');go('more')
    lab('healing')
    eq(HEALTH,0);br('84','more')
    eq(SRC,1);br('84','fix_copy')
    transfer(1,(POS,),4096,BUF,True);go('more')
    lab('fix_copy');transfer(2,(POS,),4096,BUF,True)
    lab('more');h('41ff87'+d(PAGE)+'41ff8f'+d(BUDGET));br('85','step')
    c('suspend');go('step')
    lab('stream_end')
    eq(OLD,0);br('84','no_source')
    load(OLD);context(READHASH);c('finish_hash')
    val(BAD,1);row();src(READHASH)
    h('488d7b50 b904000000 f348a7');br('85')
    val(BAD,0)
    lab('no_source')
    eq(NEED,0);br('84','stream_ok')
    load(WRITTEN);context(HASH);c('finish_hash')
    lab('stream_ok');ok()

    # Verify both replicas separately before any file repair. Only a known
    # good source can authorize a repair of the other namespace.
    lab('scrub')
    val(NEED,0);first('scrub_row')
    h('833b00');br('84','scrub_next')
    hold(ROW);val(HEALTH,0);val(SRC,1);c('stream');save(SCAN)
    val(SRC,2);c('stream');h('85c0');br('84','second_good')
    eq(SCAN,0);br('85')
    val(SRC,1);go('heal')
    lab('second_good');eq(SCAN,0);br('84','healthy')
    lab('heal');val(HEALTH,1);call('stream')
    lab('healthy');row()
    lab('scrub_next');advance('scrub_row')
    call('slot')
    for ns in (1,2):
        h('41f787'+d(MASK)+d(ns));br('85','present'+str(ns))
        transfer(ns,(HEADER,),SLOT,M,True)
        lab('present'+str(ns))
    val(MASK,3);go('list')
    lab('end')
    for k,v in expected(pair,n).items():
        if n==i.H.MIN and k=='claim':continue
        lab(k);a.raw.extend(v)
    lab('stamp64');a.raw.extend(b'PZFSL001')
    lab('stamp_m');a.raw.extend(b'PZFSM001')
    lab('limit')

@contextmanager
def resident(n,eui):
    from desktop43m import shell
    old=driver38.base
    original=board.emit
    image=native43d.image
    def base(*args,**kwargs):
        with shell(abi.w):return old(*args,**kwargs)
    class Admission(abi.z.g.Layer):
        def l(self,name):
            self.a.l(name)
            if name=='board_poll':self.a.r('e8','m_schedule')
            if name=='dev_find_nv':
                for slot in (0x80005800,0x80006000):
                    self.a.h('813e'+d(slot));self.a.r('0f84','dev_next_nv')
    def build(mod,cfg,key,pair,locked=False):
        assert locked
        link=link42.emit
        def driver(a):
            link(a)
            emit(a.a,n,eui,pair)
            for lane in range(1,SLOTS):emit(Peer(a.a,lane),n,eui,pair,lane)
            pool(a.a)
            for idx in range(2):admin(a.a,n,eui,idx)
            a.a.l('m_limit')
            # These internal displacements are position-independent. Resolve
            # once so identical local edges do not grow the DBES table.
            raw=a.a
            lo,hi=raw.labels['j_dispatch'],raw.labels['m_limit']
            keep=[]
            for pos,key in raw.fix:
                target=raw.labels.get(key,0)
                if lo<=pos+4096<hi and lo<=target<hi:
                    struct.pack_into('<i',raw.raw,pos,target-pos-4100)
                else:keep.append((pos,key))
            raw.fix[:]=keep
        with patch.object(link42,'emit',driver),patch.object(driver38,'base',base),patch.object(board,'emit',lambda a:original(Admission(a))):
            img,l=image(mod,cfg,key,pair,True)
        assert l['j_dispatch']<l['j_end'] and len(img)<=abi.BANK-4096
        region=img[l['j_dispatch']-3072:l['m_limit']-3072]
        start=l['desktop_code']-3072
        desktop=img[start:start+abi.w.Loader.pages*4096]
        print('DESKTOP',start+3072,len(desktop),sha(desktop).hex(),flush=True)
        print('RESIDENT',n,len(img),len(region),sha(region).hex(),flush=True)
        return img,l
    from lab43i import lab
    with patch.object(lab.native,'image',build):yield
