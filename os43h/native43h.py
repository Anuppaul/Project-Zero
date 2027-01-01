"""Literal x86-64 geometry, GPT construction and full-media validation for R43-H."""
from pathlib import Path
from unittest.mock import patch
import contextlib,struct,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os43g'))
import native43g as g
from native43g import prev,manager,d,sha

MIN=131072
MAX=(1<<54)-1  # complete image fits a positive signed 64-bit byte length
LAST_CHECK='49817a18'+d(MIN-1)
REAR_REQUEST='41b8'+d(MIN-33)+'41b9'+d(33*512)
CURSOR,REAR,CHUNK=0xe50,0xe58,0xe60
PMBR,FRONT,BACK=0x320000,0x320200,0x324400
SCRATCH={'part_pmbr':PMBR,'part_front':FRONT,'part_rear':BACK}
assert g.BUF+g.abi.BANK<=PMBR and BACK+33*512<=g.LIMIT
assert list(g.gaps())[-1]==(103088,27951)
old_claim=prev.claim
old_policy=g.policy
old_emit=g.emit
old_pack=manager.pack

def capacity(sectors):
    if type(sectors)!=int or not MIN<=sectors<=MAX:
        raise ValueError('expected 131072 to 2^54 - 1 logical sectors of 512 bytes')
    return sectors

def claim(pair,sectors):
    return b'PZLIVE43'+struct.pack('<Q',capacity(sectors)-1)+old_claim(pair,False)[16:]

def policy(pair,pin,primary,catalog,eui,sectors):
    p=old_policy(pair,pin,primary,catalog,eui)
    profile=(b'PZ43H001'+pair+pin+sha(primary)+catalog+p['target']+p['archive']+
             struct.pack('<IQ',512,capacity(sectors)))
    grant=sha(profile)
    bind=sha(b'PZ43H-BIND'+grant)
    seal=sha(b'PZ43H-SEAL'+grant)
    ready=sha(bytes(32)+grant)
    bound=sha(ready+bind)
    p.update(grant=grant,ready=ready,bound=bound,spent=sha(bound+seal),
             bind=g.EXTEND+bind,seal=g.EXTEND+seal,
             pending=(b'PZSTAG4H'+grant+profile).ljust(512,b'\0'))
    return p

class Primary(prev.Scan):
    # All three ordinary manager size checks use the signed claim's 64-bit field.
    def l(self,name):
        super().l(name)
        if name=='release_marker':self.labels['h_last']=self.labels[name]+8
    def h(self,raw):
        if raw==LAST_CHECK:
            super().h('4d8b4a18')
            self.r('4c3b0d','h_last')
        else:super().h(raw)

def check_call(a,label):
    a.r('e8',label);a.h('4885c0');a.r('0f85','g_fail')

def tail(a):
    # Finish g_free with the variable interval [103088, LastBlock - 32).
    # R8 is an EFI_LBA. Each invocation checks the entire interval in <=1 MiB reads.
    h,L,r=a.h,a.l,a.r
    L('h_tail')
    h('49c787'+d(CURSOR)+d(103088))
    L('h_chunk')
    h('4d8b87'+d(CURSOR)+'498b87'+d(REAR)+'4c29c0')
    r('0f82','g_fail');r('0f84','h_tail_ok')
    h('b900080000 4839c8 480f42c8 41898f'+d(CHUNK))
    h('4189c9 41c1e109')
    check_call(a,'g_read')
    h('418b8f'+d(CHUNK)+'49018f'+d(CURSOR));r('0f82','g_fail')
    h('c1e106 498dbf'+d(g.BUF)+'31c0 f348af');r('0f85','g_fail')
    r('e9','h_chunk')
    L('h_tail_ok');h('31c0 4883c438 c3')

class Recovery(g.Link):
    # Link against R43-G's checked block/TPM state machine, leaving its
    # archived executable and fixed-capacity format unchanged.
    def l(self,name):
        if name=='g_torn':
            assert 'g_gap_7' in self.labels and 'g_gap_8' not in self.labels
            self.truncate('g_gap_7')
            tail(self)
        super().l(name)
        if name=='release_marker':self.labels['h_last']=self.labels[name]+8

    def h(self,raw):
        if raw==LAST_CHECK:
            if 'rel_scan_next' not in self.labels:
                # Archive remains a 64 MiB disk. Enforce the exact geometry
                # for each role again once its device path is known.
                self.l('h_scan')
                super().h('4d8b4a18')
                self.r('4c3b0d','h_last');self.r('0f84','h_candidate')
                super().h(raw)
                self.l('h_candidate')
                return
            if 'g_target' in self.labels and 'g_archive' not in self.labels:
                self.l('h_recheck')
                super().h('4d8b4a18');self.r('4c3b0d','h_last')
                return
        if raw==REAR_REQUEST:
            label='h_rear_'+str(sum(s.startswith('h_rear_') for s in self.labels))
            self.l(label)
            super().h('4d8b87'+d(REAR))
            self.r('4c8b0d','h_last')
            super().h('4983e920 4d39c8');self.r('0f85','g_fail')
            super().h('41b9'+d(33*512))
            return
        if raw=='4c89442428 4c894c2430' and 'g_read' in self.labels and 'g_source' not in self.labels:
            self.l('h_read_bounds')
            super().h('4c89c8 48ffc8 483d'+d(g.abi.BANK-1));self.r('0f87','g_fail')
            super().h('41f7c1ff010000');self.r('0f85','g_fail')
            super().h('48c1e809 4c01c0');self.r('0f82','g_fail')
            self.r('483b05','h_last');self.r('0f87','g_fail')
        super().h(raw)

    def r(self,op,label):
        if op=='488d0d' and label=='g_msg_trusted':
            self.l('h_plan_site')
            self.h('498b4720 488b4818')
            super().r('488b15','h_last')
            check_call(self,'h_plan')
        super().r(op,label)

def plan(a):
    # Input RCX = measured LastBlock, RDX = signed LastBlock, R15 = private state.
    # No firmware calls or disk-supplied GPT parameters. Emit both header CRCs.
    h,L,r=a.h,a.l,a.r
    def src(at):h('498db7'+d(at))
    def store(at):h('498987'+d(at))
    def crc(at,n):src(at);h('b9'+d(n));r('e8','h_crc')
    L('h_plan')
    h('4883ec38 fc 4839d1');r('0f85','g_fail')
    h('4881f9'+d(MIN-1));r('0f82','g_fail')
    h('48b8');a.q(MAX-1);h('4839c1');r('0f87','g_fail')
    h('488d41e0');store(REAR)
    for label,size in [('part_pmbr',512),('part_front',16896),('part_rear',16896)]:
        r('488d35','template_'+label)
        h('498dbf'+d(SCRATCH[label])+'b9'+d(size//8)+'f348a5')
    # Front.AlternateLBA = Rear.MyLBA = LastBlock.
    bh=BACK+16384
    h('498b87'+d(REAR));store(bh+72)
    h('4883c020');store(FRONT+32);store(bh+24)
    h('baffffffff 4839d0 0f47c2 418987'+d(PMBR+458))
    h('498b87'+d(REAR)+'48ffc8');store(FRONT+48);store(bh+48)
    src(FRONT+512);h('498dbf'+d(BACK)+'b900080000 f348a7');r('0f85','g_fail')
    crc(BACK,16384)
    for base in (FRONT,bh):
        h('413b87'+d(base+88));r('0f85','g_fail')
    for base in (FRONT,bh):
        h('41c787'+d(base+16)+'00000000')
        crc(base,92)
        h('418987'+d(base+16))
    h('31c0 4883c438 c3')
    L('h_crc');h('b8ffffffff')
    L('h_octet');h('3206 48ffc6 ba08000000')
    L('h_bit');h('d1e8');r('0f83','h_shift')
    h('352083b8ed')
    L('h_shift');h('ffca');r('0f85','h_bit')
    h('ffc9');r('0f85','h_octet')
    h('f7d0 c3')
    L('h_end')

@contextlib.contextmanager
def geometry(sectors):
    capacity(sectors)
    def role(pair,mirror):return old_claim(pair,True) if mirror else claim(pair,sectors)
    with patch.object(prev,'claim',role),patch.object(prev,'Scan',Primary):yield

def primary(pair,pin,sectors):
    with geometry(sectors):return prev.selector(pair,pin)

def selector(pair,pin,ordinary,catalog,eui,sectors):
    def constants(*args):return policy(*args,sectors)
    def emit(a,payload):
        old_emit(a,payload)
        plan(a)
        for key in SCRATCH:payload['template_'+key]=payload.pop(key)
        for key in payload:
            if key.startswith('g_msg_'):payload[key]=payload[key].replace(b'PZ43G:',b'PZ43H:')
        assert all(k in a.labels for k in ('h_scan','h_recheck','h_plan_site','h_tail','h_read_bounds'))
        assert sum(k.startswith('h_rear_') for k in a.labels)==4
    def pack(a,data,state_bytes=None):
        if state_bytes is None:return old_pack(a,data)
        return old_pack(a,data,aliases=SCRATCH,state_bytes=state_bytes)
    with (geometry(sectors),patch.object(g,'Link',Recovery),patch.object(g,'policy',constants),
          patch.object(g,'emit',emit),patch.object(manager,'pack',pack)):
        return g.selector(pair,pin,ordinary,catalog,eui)
