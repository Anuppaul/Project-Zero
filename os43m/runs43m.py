"""Native bounded scatter allocation. Only layout and relative fixups run here."""
from native43j import D,M,ENT,END,QUOTA,NEED,START,DST,OLD,d

# The authenticated slot header has 432 spare bytes after its geometry.
# 36 (owner row + 1, physical start, page count) records in stream order.
MORE=M+80
MAX=36
SPACE=D+0x64000
COUNT=D+0x3720
VEC=D+0x3800
SRCV=D+0x3a00
LIMIT=D+0x3724
PASSES=D+0x3728
REMAIN=D+0x372c
FREE=D+0x3730
BUDGET=D+0x3020
CANCEL=D+0x3028
WRITTEN=D+0x3078
assert MORE+12*MAX==ENT and SRCV+8*(MAX+1)<D+0x4000
assert SPACE+(1024+36+7*37)*8<D+0x68000

def prepare(a,s,peers):
    h=a.h
    def L(k):a.l('j_'+k)
    def br(cc,k):a.r('0f'+cc,'j_'+k)
    def go(k):a.r('e9','j_'+k)
    def set32(x,v):h('41c787'+d(x+s)+d(v))
    def get(x):h('418b87'+d(x+s))
    def put(x):h('418987'+d(x+s))
    # PLAN excludes other writers until the candidate has been reserved.
    # All pairs in SPACE are (first, count), including uncommitted reservations.
    h('498dbf'+d(SPACE)+'498d9f'+d(ENT))
    L('collect')
    h('833b00');br('84','empty_row')
    h('8b4304 ab 8b437c 85c0 0f44430c ab')
    L('empty_row')
    h('4881c380000000 498d87'+d(END)+'4839c3');br('82','collect')
    h('498db7'+d(MORE)+'b9'+d(MAX)+'31d2')
    L('collect_extra')
    h('833e00');br('84','hole')
    h('488b4604 48ab');go('counted')
    L('hole');h('ffc2')
    L('counted');h('4883c60c ffc9');br('85','collect_extra')
    for i,off in enumerate(peers):
        h('4183bf'+d(D+0x30a0+off)+'01');br('85','next_peer'+str(i))
        h('418b8f'+d(COUNT+off)+'29ca ffc2 498db7'+d(VEC+off)+'f348a5')
        L('next_peer'+str(i))
    # EDX is the remaining budget of continuation records. An ordinary
    # contiguous plan will not consume any continuation.
    h('418997'+d(FREE+s)+'4989fb')
    set32(PASSES,0)
    L('restart_plan');set32(COUNT,0)
    get(NEED);put(REMAIN)
    h('4531c0')
    L('candidate')
    h('4183bf'+d(CANCEL+s)+'00');br('85','cancelled')
    h('41ff8f'+d(BUDGET+s));br('85','fit')
    a.r('e8','j_suspend')
    L('fit')
    h('453b87'+d(QUOTA));br('83','miss')
    h('458b8f'+d(QUOTA)+'4589c2 498db7'+d(SPACE))
    # R8D proposed first page, R9D nearest occupied start, R10D end
    # of all intervals covering this page. Inputs need no sorted order.
    L('exclude')
    h('4c39de');br('83','examined')
    h('8b06 8b5604 4883c608 01c2');br('82','bad')
    h('413b97'+d(QUOTA));br('87','bad')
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
    h('418b97'+d(COUNT+s)+'83fa25');br('83','full')
    h('413b97'+d(FREE+s));br('87','full')
    h('498dbf'+d(VEC+s)+'448904d7 8944d704 41ff87'+d(COUNT+s))
    h('412987'+d(REMAIN+s));br('84','reserved')
    h('4589c8');go('candidate')
    L('miss')
    get(PASSES);h('85c0');br('85','full')
    set32(PASSES,1);go('restart_plan')
    L('reserved');get(VEC);put(START)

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

def write_runs(a,s):
    h=a.h
    def L(k):a.l('j_'+k)
    def br(cc,k):a.r('0f'+cc,'j_'+k)
    # Truncation or an in-place suffix update can use less than the plan.
    h('458b87'+d(WRITTEN+s)+'498db7'+d(VEC+s)+'8b5604 4139d0')
    br('86','packed_runs')
    h('89537c 4129d0 4883c608')
    a.r('488d3d','j_stamp_m');h('488b07 498987'+d(M+32))
    owner(h)
    h('498dbf'+d(MORE)+'b9'+d(MAX))
    L('put_run')
    h('833f00');br('85','occupied')
    h('8907 8b16 895704 8b5604 4439c2 410f47d0 895708 4883c608 4129d0')
    br('84','packed_runs')
    L('occupied');h('4883c70c ffc9');br('85','put_run')
    a.r('e9','j_bad')
    L('packed_runs')

def paths(a,s):
    # Reconstruct this source's run order, validating lengths, total and
    # each exclusive end before ever forming an LBA.
    h=a.h
    def L(k):a.l('j_'+k)
    def br(cc,k='bad'):a.r('0f'+cc,'j_'+k)
    h('498dbf'+d(SRCV+s)+'8b4304 ab 8b537c 85d2 0f44530c 895700 4883c704')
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
    h('4585c0');br('85')
    h('45898f'+d(LIMIT+s))

def locations(a,s,writing):
    # Input EAX is a physical stream index. Return a volume page in EAX.
    tag='j_map_'+('out' if writing else 'in')
    h=a.h
    h('498db7'+d((VEC if writing else SRCV)+s)+'418b8f'+d((COUNT if writing else LIMIT)+s))
    a.l(tag);h('3b4604');a.r('0f82',tag+'_here')
    h('2b4604 4883c608 ffc9');a.r('0f85',tag)
    a.r('e9','j_bad')
    a.l(tag+'_here');h('0306');a.r('0f82','j_bad')
    h('413b87'+d(QUOTA));a.r('0f83','j_bad')
