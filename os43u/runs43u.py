"""Native scatter allocation and dynamic directory metadata. Only layout and relative fixups run here."""
from native43j import D,M,ENT,END,QUOTA,NEED,START,DST,OLD,d,NAME,ROW,OP
from layout43u import BOUNDARY,SLOTS,STRAND,STEP

# The authenticated slot header has 432 spare bytes after its geometry.
# 36 (owner row + 1, physical start, page count) records in stream order.
MORE=M+80
MAX=36
SPACE=D+0x60000
COUNT=D+0x3720
VEC=D+0x3800
SRCV=D+0x4800
LIMIT=D+0x3724
PASSES=D+0x3728
REMAIN=D+0x372c
FREE=D+0x3730
BUDGET=D+0x3020
CANCEL=D+0x3028
WRITTEN=D+0x3078
EXCOUNT=D+0x3738
EXLIST=D+0x5800
HELD=D+0x30a0
MAXRUN=(SRCV-VEC)//8
assert MORE+12*MAX==ENT and SRCV+8*MAXRUN==EXLIST
assert SPACE+(1024*13+MAX+SLOTS)*8<=D+STRAND

def peers(a,tag,body):
    # Walk the same resident arena as the scheduler. R10 points at the
    # candidate and R11D is the slot number. The current job is excluded.
    h=a.h
    h('4d89fa 4531db')
    a.l(tag);h('4939ea');a.r('0f84',tag+'_skip')
    h('4183ba'+d(HELD)+'01');a.r('0f85',tag+'_skip')
    body(tag+'_skip')
    a.l(tag+'_skip');h('41ffc3 4183fb01');a.r('0f85',tag+'_later')
    h('4d8d97'+d(STRAND));a.r('e9',tag)
    a.l(tag+'_later');h('4981c2'+d(STEP)+'4183fb%02x'%SLOTS);a.r('0f82',tag)

def conflicts(a):
    h,r,L=a.h,a.r,a.l
    L('j_locked')
    def row(skip):
        for off in (ROW,DST):
            h('493b9a'+d(off));r('0f84','j_taken')
        h('418b8a'+d(EXCOUNT)+'498dba'+d(EXLIST)+'4889d8 85c9');r('0f84',skip)
        h('f248af');r('0f84','j_taken')
    peers(a,'j_rows',row)
    h('31c0 c3')
    L('j_duplicate_peer')
    def name(skip):
        h('4183ba'+d(OP)+'29');r('0f85',skip)
        h('488db5'+d(NAME)+'498dba'+d(NAME)+'6a0859 f348a7');r('0f84','j_taken')
    peers(a,'j_names',name)
    h('31c0 c3')
    L('j_taken');h('6a0158 c3')

def prepare(a):
    h=a.h
    def L(k):a.l('j_'+k)
    def br(cc,k):a.r('0f'+cc,'j_'+k)
    def go(k):a.r('e9','j_'+k)
    def set32(x,v):h('c785'+d(x)+d(v))
    def get(x):h('8b85'+d(x))
    def put(x):h('8985'+d(x))
    # PLAN excludes other writers until the candidate has been reserved.
    # All pairs in SPACE are (first, count), including uncommitted reservations.
    h('498dbf'+d(SPACE)+'498d9f'+d(ENT))
    L('collect')
    h('833b00');br('84','empty_row')
    h('833b03');br('85','collect_head')
    h('8b4b08 83f90d');br('87','bad')
    h('488d7318 f348a5');go('empty_row')
    L('collect_head');h('8b4304 ab 8b437c 85c0 0f44430c ab')
    L('empty_row')
    h('4881c380000000 498d87'+d(END)+'4839c3');br('82','collect')
    h('498db7'+d(MORE)+'b9'+d(MAX)+'31d2')
    L('collect_extra')
    h('833e00');br('84','hole')
    h('488b4604 48ab');go('counted')
    L('hole');h('ffc2')
    L('counted');h('4883c60c ffc9');br('85','collect_extra')
    def pending(skip):
        h('418b8a'+d(COUNT)+'4183ba'+d(EXCOUNT)+'00');br('85','peer_copy')
        h('29ca ffc2')
        L('peer_copy')
        h('488d04cf 4d8d87'+d(D+STRAND)+'4c39c0');br('87','bad')
        h('498db2'+d(VEC)+'f348a5')
    peers(a,'j_pending_ranges',pending)
    # EDX is the remaining budget of continuation records. An ordinary
    # contiguous plan will not consume any continuation.
    h('8995'+d(FREE)+'4989fb');set32(EXCOUNT,0)
    set32(PASSES,0)
    L('restart_plan');set32(COUNT,0)
    get(NEED);put(REMAIN)
    h('4531c0')
    L('candidate')
    h('83bd'+d(CANCEL)+'00');br('85','cancelled')
    h('ff8d'+d(BUDGET));br('85','fit')
    a.r('e8','j_suspend')
    L('fit')
    h('453b87'+d(BOUNDARY));br('83','miss')
    h('458b8f'+d(BOUNDARY)+'4589c2 498db7'+d(SPACE))
    # R8D proposed first page, R9D nearest occupied start, R10D end
    # of all intervals covering this page. Inputs need no sorted order.
    L('exclude')
    h('4c39de');br('83','examined')
    h('8b06 8b5604 4883c608 01c2');br('82','bad')
    h('413b97'+d(BOUNDARY));br('87','bad')
    h('4439c0');br('87','later')
    h('4139d2 440f42d2');go('exclude')
    L('later');h('4139c1 440f47c8');go('exclude')
    L('examined')
    h('4539c2');br('84','unused')
    h('4589d0');go('candidate')
    L('unused');h('4589ca 4529c2')
    get(REMAIN);h('4439d0');br('86','reserve_run')
    get(PASSES);h('85c0');br('85','part')
    h('4589c8');go('candidate')
    L('part');h('4489d0')
    L('reserve_run')
    h('8b95'+d(COUNT)+'81fa'+d(MAXRUN));br('83','full')
    h('488dbd'+d(VEC)+'448904d7 8944d704 ff85'+d(COUNT))
    h('2985'+d(REMAIN));br('84','reserved')
    h('4589c8');go('candidate')
    L('miss')
    get(PASSES);h('85c0');br('85','full')
    set32(PASSES,1);go('restart_plan')
    L('reserved');get(VEC);put(START)
    # Reserve extension rows before allowing another writer to plan.
    get(COUNT);h('ffc8 3b85'+d(FREE));br('86','planned')
    h('83c00c 31d2 b90d000000 f7f1 4189c0 498d9f'+d(END))
    L('take_row');h('4881eb80000000 498d87'+d(ENT)+'4839c3');br('82','full')
    h('833b00');br('85','take_row')
    h('483b9d'+d(DST));br('84','take_row')
    a.r('e8','j_locked');h('85c0');br('85','take_row')
    get(EXCOUNT);h('48899cc5'+d(EXLIST)+'ff85'+d(EXCOUNT)+'41ffc8');br('85','take_row')
    L('planned')

def owner(h):
    h('498d97'+d(ENT)+'4889d8 4829d0 48c1e807 ffc0')

def unlink(a):
    # A row remains pinned until publication. No directory pointer is on disk.
    h=a.h
    name='j_drop'+str(len(a.raw))
    owner(h)
    h('498db7'+d(MORE)+'b9'+d(MAX))
    a.l(name);h('3906');a.r('0f85',name+'next')
    h('48c70600000000 c7460800000000')
    a.l(name+'next');h('4883c60c ffc9');a.r('0f85',name)
    h('4189c0 498db7'+d(ENT))
    a.l(name+'ext');h('833e03');a.r('0f85',name+'more')
    h('44394604');a.r('0f85',name+'more')
    h('4889f7 31c0 b910000000 f348ab')
    a.l(name+'more');h('4881c680000000 498d87'+d(END)+'4839c6');a.r('0f82',name+'ext')

def write_runs(a):
    h=a.h
    def L(k):a.l('j_'+k)
    def br(cc,k):a.r('0f'+cc,'j_'+k)
    # Truncation or an in-place suffix update can use less than the plan.
    h('448b85'+d(WRITTEN)+'488db5'+d(VEC)+'8b5604 4139d0')
    br('86','packed_runs')
    h('89537c 4129d0 4883c608')
    h('83bd'+d(EXCOUNT)+'00');br('85','ext_rows')
    a.r('488d3d','j_stamp_n');h('488b07 493987'+d(M+32));br('84','header_ok')
    a.r('488d3d','j_stamp_m');h('488b07 498987'+d(M+32))
    L('header_ok')
    owner(h)
    h('498dbf'+d(MORE)+'b9'+d(MAX))
    L('put_run')
    h('833f00');br('85','occupied')
    h('8907 8b16 895704 8b5604 4439c2 410f47d0 895708 4883c608 4129d0')
    br('84','packed_runs')
    L('occupied');h('4883c70c ffc9');br('85','put_run')
    a.r('e9','j_bad')
    # Type 3 rows carry an owner and up to 13 ordered (page,count)
    # pairs. The @ marker also keeps them out of the Files namespace.
    L('ext_rows');a.r('488d3d','j_stamp_n');h('488b07 498987'+d(M+32))
    owner(h);h('4189c1 4531d2')
    L('write_row')
    h('443b95'+d(EXCOUNT));br('83','bad')
    h('4e8b9cd5'+d(EXLIST)+'41ffc2 41833b00');br('85','bad')
    h('4c89df 31c0 b910000000 f348ab 41c70303000000 45894b04 41c6431040')
    h('498d7b18')
    L('write_pair')
    h('8b06 ab 8b4604 4439c0 410f47c0 ab 4883c608 41ff4308 4129c0')
    br('84','packed_runs')
    h('41837b080d');br('82','write_pair');a.r('e9','j_write_row')
    L('packed_runs')

def paths(a):
    # Reconstruct this source's run order, validating lengths, total and
    # each exclusive end before ever forming an LBA.
    h=a.h
    def L(k):a.l('j_'+k)
    def br(cc,k='bad'):a.r('0f'+cc,'j_'+k)
    h('488dbd'+d(SRCV)+'8b4304 ab 8b537c 85d2 0f44530c 895700 4883c704')
    h('01d0');br('82')
    h('413b87'+d(QUOTA));br('87')
    h('448b430c 4129d0');br('82')
    h('41b901000000')
    owner(h);h('498db7'+d(MORE)+'b9'+d(MAX))
    L('gather_runs')
    h('3906');br('85','next_run')
    h('448b5608 4585d2');br('84')
    h('4529d0');br('82')
    h('44035604');br('82')
    h('453b97'+d(QUOTA));br('87')
    h('488b5604 488917 4883c708 41ffc1')
    L('next_run');h('4883c60c ffc9');br('85','gather_runs')
    h('498db7'+d(END))
    L('read_row')
    h('4881ee80000000 833e03');br('85','read_next')
    h('394604');br('85','read_next')
    h('8b4e08 ffc9 83f90c');br('87')
    h('ffc1 4c8d5e18')
    L('read_pair')
    h('4181f9'+d(MAXRUN));br('83')
    h('458b5304 4585d2');br('84')
    h('4529d0');br('82')
    h('450313');br('82')
    h('453b97'+d(QUOTA));br('87')
    h('498b13 488917 4883c708 4983c308 41ffc1 ffc9');br('85','read_pair')
    L('read_next');h('498d97'+d(ENT)+'4839d6');br('87','read_row')
    h('4585c0');br('85')
    h('44898d'+d(LIMIT))

def locations(a,writing):
    # Input EAX is a physical stream index. Return a volume page in EAX.
    tag='j_map_'+('out' if writing else 'in')
    h=a.h
    h('488db5'+d(VEC if writing else SRCV)+'8b8d'+d(COUNT if writing else LIMIT))
    a.l(tag);h('3b4604');a.r('0f82',tag+'_here')
    h('2b4604 4883c608 ffc9');a.r('0f85',tag)
    a.r('e9','j_bad')
    a.l(tag+'_here');h('0306');a.r('0f82','j_bad')
    h('413b87'+d(BOUNDARY if writing else QUOTA));a.r('0f83','j_bad')
