"""External package placement. Native decoding and RX page ownership in Zero OS."""
from layout44ae5 import *
import registry_abi as abi
import frames
from contextlib import contextmanager
from unittest.mock import patch
from functools import lru_cache

MAGIC=b'PZXT0001'
LIMIT=78*4096
SPLIT=16*4096
ENTRY=abi.VA+0x401000

@lru_cache(maxsize=4)
def packet(raw):
    # Literal spans and overlapping backward copies. All offsets are within
    # this signed extent. No dictionary or host data accompanies the package.
    if not 0<len(raw)<=LIMIT-SPLIT:raise ValueError('extent size')
    out=bytearray(MAGIC+struct.pack('<I',len(raw)))
    recent={}
    i=start=0
    def flush(end):
        nonlocal start
        while end>start:
            n=min(128,end-start)
            out.append(n-1)
            out.extend(raw[start:start+n])
            start+=n
    while i<len(raw):
        key=raw[i:i+4]
        pos=recent.get(key,-65536)
        recent[key]=i
        if i-pos<=65535:
            n=4
            while n<130 and i+n<len(raw) and raw[i+n]==raw[pos+n]:n+=1
            flush(i)
            out.extend(struct.pack('<BH',n+125,i-pos))
            for k in range(i+1,i+n):recent[raw[k:k+4]]=k
            i+=n
            start=i
        else:i+=1
    flush(i)
    if len(out)>MAX_PACK:raise ValueError('signed record capacity')
    return bytes(out)

import hashlib,registry,native44d as nd
from store40 import board
HEAD=74240
MAX_PACK=63*4096
BANK=14336
SOURCE_LBA=8192
HEAP_PHYS=nd.END
HEAP_PAGES=2*SPAN_M//4096
BUF_M=HEAP_PHYS+HEAP_PAGES*4096
TABLE_N=BUF_M+MAX_PACK+4096
TABLE_UNDO=TABLE_N+4096
PAGES_N=TABLE_UNDO+4096
NET2=PAGES_N+4096
NET_PT=NET2+(LANES-1)*0x3000
NET_COUNT=NET_PT+0x3000
EXTRA=NET_COUNT+0x1000
EXTRA_N=(LONG_END-CONTEXT)//4096
LEAF=(CONTEXT-0x400000)//4096
VAULT=BUF_M  # Package staging belongs to the supervisor and is idle during profile I/O.
END_M=EXTRA+EXTRA_N*4096
STORE_LBA=BANK+1344
assert STORE_LBA+384<=16384
assert LEAF>321 and LEAF+EXTRA_N<=512
META=abi.WORK+69888
assert END_M<0x1800000
def manifest(extra):
    return (MAGIC+struct.pack('<I',len(extra))+hashlib.sha256(extra).digest()).ljust(4096,bytes(1))

def unpack(pkg):
    stream=pkg[HEAD:]
    assert manifest(stream)==pkg[69888:73984]
    return pkg[256:65792]+decode(stream)

def decode(stream):
    size=len(stream)
    assert 12<size<=MAX_PACK and stream[:8]==MAGIC
    goal=struct.unpack_from('<I',stream,8)[0]
    assert 0<goal<=LIMIT-SPLIT
    out=bytearray()
    i=12
    while i<size:
        op=stream[i]
        i+=1
        if op<128:
            out.extend(stream[i:i+op+1])
            i+=op+1
        else:
            distance=struct.unpack_from('<H',stream,i)[0]
            i+=2
            assert 0<distance<=len(out)
            for _ in range(op-125):out.append(out[-distance])
        assert len(out)<=goal
    assert i==size and len(out)==goal
    return bytes(out)

def decoder(a):
    # RDI, EDX output base and exact bytes. RSI, ECX input base and length.
    # R8 input end, R9 output end, R10 output start. Fail before any overrun.
    h,L,j=a.h,a.l,a.r
    def br(cc,n='xl_bad'):j('0f'+cc,n)
    L('xl_decode')
    h('fc 4c8d040e 4c8d0c17 4989fa')
    L('xl_token');h('4c39c6');br('84','xl_end');br('87')
    h('0fb60e 48ffc6 80f980');br('83','xl_match')
    h('ffc1 488d040e 4c39c0');br('87')
    h('488d040f 4c39c8');br('87')
    h('f3a4');j('e9','xl_token')
    L('xl_match')
    h('488d4602 4c39c0');br('87')
    h('0fb716 4883c602 85d2');br('84')
    h('4889f8 4c29d0 4839d0');br('82')
    h('83e97d 488d040f 4c39c8');br('87')
    h('56 4889fe 4829d6 f3a4 5e');j('e9','xl_token')
    L('xl_end');h('4c39cf');br('85')
    h('31c0 c3')
    L('xl_bad');h('6aff58 c3')

# Read the extension from distribution NVMe at install time. The signed
# header binds its byte count and SHA-256. Commit the inactive bank before
# the base catalog changes. On every admission read only that row's bank.
def storage(a):
    h,j,L=a.h,a.r,a.l
    def br(c,n='xm_bad'):j('0f'+c,n)
    def call(n):j('e8',n)
    def good():h('4885c0');br('85')
    def bank():
        h('8b4514 83f801');br('87')
        h('c1e009 05'+d(BANK)+'418b8f'+d(META+8)+'81c1ff010000 c1e909 498d97'+d(BUF_M))
    L('xm_import');h('53 55 4154 4155 4156 498daf'+d(board.D)+'49bc'+q(board.MM)+"4531f6")
    L('xm_more')
    h('bb01000000 b802000000');call('nv_new')
    h('c7470401000000 488d8500a00000 48894718 4489f0 c1e809 05'+d(SOURCE_LBA)+'894728 c7473007000000')
    call('nv_submit');h('85c0');j('0f85','xm_nv_end')
    h('4b8dbc37'+d(BUF_M)+'488db500a00000 b900020000 f348a5 4181c600100000 453bb7'+d(META+8))
    br('82','xm_more');h('31c0')
    L('xm_nv_end');h('415e415d415c5d5bc3')
    L('xm_check')
    h('498d8f'+d(BUF_M)+'418b97'+d(META+8)+'4d8d87'+d(BUF_M+MAX_PACK))
    call('n_sha256')
    h('498db7'+d(META+12)+'498dbf'+d(BUF_M+MAX_PACK)+'6a0459 f348a7');br('85')
    h('48b8'+MAGIC.hex()+'493987'+d(BUF_M));br('85')
    h('418b87'+d(BUF_M+8)+'ffc8 3d'+d(LIMIT-SPLIT));br('83')
    L('xm_ok');h('31c0 c3')
    L('xm_bad');h('6aff58 c3')
    L('xm_store')
    h('4181bf'+d(abi.WORK+12)+d(base.IDENT));br('85','xm_ok')
    h('4183bf'+d(abi.WORK+24)+'14');br('82','xm_ok')
    h('48b8'+MAGIC.hex()+'493987'+d(META));br('85')
    h('418b87'+d(META+8)+'83f80c');br('86')
    h('3d'+d(MAX_PACK));br('87')
    h('4183bf'+d(abi.WORK+32)+'00');br('85')
    h('85db');br('84','xm_load')
    call('xm_import');good();call('xm_check');good()
    bank();call('cat_write');good();call('blk_flush');good()
    L('xm_load');bank();call('cat_read');good();j('e9','xm_check')

class CatalogLayer:
    def __init__(self,a):self.a=a
    def __getattr__(self,k):return getattr(self.a,k)
    def l(self,name):
        self.a.l(name)
        if name=='step_first':
            self.a.h('53 bb01000000');self.a.r('e8','xm_store')
            self.a.h('5b 4885c0');self.a.r('0f85','step_bad')
    def h(self,s):
        if s=='498d87'+d(abi.WORK) and 'reg_admit' in self.a.labels and 'admit_bad' not in self.a.labels:
            self.a.h('53 31db');self.a.r('e8','xm_store')
            self.a.h('5b 4885c0');self.a.r('0f85','admit_bad')
        self.a.h(s)

class Extent:
    def __init__(self,a):self.a=a
    def __getattr__(self,k):return getattr(self.a,k)
    def h(self,s):
        h,j,L=self.a.h,self.a.r,self.a.l
        # Index zero and the final supervisor guard remain reserved. The
        # single browser uses a separate contiguous lease below slot two.
        if s=='81fa40000000':s='81fa01000000'
        if s=='498b6e58 4883fd07':s='498b6e58 4881fd14010000'
        if s=='bb18000000 83c518':
            h('4983bd1020000000');j('0f84','xn_normal')
            # Request 257 is a read of the resident PIT tick, after
            # authentication and context selection. It cannot resize.
            h('4881fd01010000');j('0f82','resize_q');j('0f84','time_s')
            h('81fd13010000');j('0f82','lease_s')
            j('e8','profile_s');j('e9','heap_done')
            L('lease_s');h('81ed02010000');j('e8','channels_s');j('e9','heap_done')
            L('time_s')
            h('498b87'+d(abi.TICK));j('e9','heap_done')
            L('resize_q');j('e8','xn_resize');j('e9','heap_done')
            L('xn_normal');h('4883fd07');j('0f86','xn_short')
            h('48c7c0eaffffff');j('e9','heap_done');L('xn_short')
            h('4983bdb030000000');j('0f84','xm_heap')
            h('48c7c0eaffffff');j('e9','heap_done');L('xm_heap')
        if s=='31c0' and 'other_app' in self.a.labels and 'build_abort' not in self.a.labels:
            h('4983bd0820000000');j('0f84','xm_none')
            j('e8','xm_heap_pages');L('xm_none')
        h(s)
        if s=='4889d7 498db7'+d(abi.WORK+256)+'418b8f'+d(abi.WORK+20)+'f3a4':
            h('4181bf'+d(abi.WORK+12)+d(base.IDENT));j('0f85','xm_regular')
            h('4183bf'+d(abi.WORK+24)+'14');j('0f82','xm_regular')
            j('e8','xm_map');h('85c0');j('0f85','build_abort')
            L('xm_regular')
        if s=='49c7450800000000 0f20d8 0f22d8 bb1f000000':
            h('4983bd0820000000');j('0f84','xm_ordinary')
            h('498dbf'+d(HEAP_PHYS)+'31c0 b9'+d(HEAP_PAGES*512)+'f348ab')
            h('498dbf'+d(EXTRA)+'31c0 b9'+d(EXTRA_N*512)+'f348ab')
            h('498dbf'+d(VAULT)+'31c0 b900620000 f348ab')
            h('55 31ed');j('e8','xn_resize');j('e8','channels_s');h('5d')
            h('498dbf'+d(TABLE_N)+'31c0 b900040000 f348ab')
            h('53 bb3e000000');j('e8','xm_release');h('5b')
            L('xm_ordinary')

def mapping(a):
    h,j,L=a.h,a.r,a.l
    def call(n):j('e8',n)
    L('xm_map');h('53 55 418baf'+d(BUF_M+8)+'81c5ff0f0000 c1ed0c 31db')
    L('xm_alloc');h('8d5301');call('frame_alloc');h('4885c0');j('0f84','xm_abort')
    h('ffc3 39eb');j('0f82','xm_alloc')
    h('48bf'+q(abi.ARENA+4096)+'89e9 c1e109 48b8cccccccccccccccc f348ab')
    h('48bf'+q(abi.ARENA+4096)+'498db7'+d(BUF_M+12)+'418b97'+d(BUF_M+8)+'418b8f'+d(META+8)+'83e90c')
    call('xl_decode');h('85c0');j('0f85','xm_abort')
    h('bb01000000')
    L('xm_seal');h('89da 498dbf'+d(0x23000)+'498db7'+d(abi.PTA)+'31c9')
    call('vm_protect');h('4885c0');j('0f85','panic')
    h('418b84df'+d(abi.PTA)+'2500f0ffff 4883c805 498984df'+d(TABLE_N)+' ffc3 39eb')
    j('0f86','xm_seal')
    h('498dbd00700000 31c0 b900020000 f348ab 31c0 5d 5b c3')
    L('xm_heap_pages')
    h('498d87'+d(NET_PT)+'4883c807 49898520200000 480500100000 49898528200000 480500100000 49898530200000')
    h('498dbf'+d(NET_PT)+'31c0 b900080000 f348ab')
    h('498d87'+d(TABLE_N)+'4883c807 49898510200000 480500100000 49898518200000')
    h('498dbf'+d(HEAP_PHYS)+'31c0 b9'+d(HEAP_PAGES*512)+'f348ab')
    h('498d87'+d(HEAP_PHYS)+'48ba0700000000000080 4809d0 498dbf'+d(nd.TABLE+433*8)+'b9'+d(HEAP_PAGES))
    L('xm_data');h('48ab 480500100000 ffc9');j('0f85','xm_data')
    h('498dbf'+d(EXTRA)+'31c0 b9'+d(EXTRA_N*512)+'f348ab')
    h('498d87'+d(EXTRA)+'48ba0700000000000080 4809d0 498dbf'+d(TABLE_UNDO+LEAF*8)+'b9'+d(EXTRA_N))
    L('extra_r');h('48ab 480500100000 ffc9');j('0f85','extra_r')
    h('c3')
    L('xm_abort');call('xm_release');h('6aff58 5d 5b c3')
    L('xm_release');h('85db');j('0f84','xm_released')
    L('xm_free');h('4983bcdf'+d(abi.PTA)+'00');j('0f84','xm_next')
    h('89da');call('frame_free')
    L('xm_next');h('ffcb');j('0f85','xm_free')
    L('xm_released');h('c3')

@contextmanager
def expanded():
    import work43d
    ata=work43d.original
    class Banks:
        def __init__(self,a):self.a=a
        def __getattr__(self,k):return getattr(self.a,k)
        def h(self,s):
            if s=='483d'+d(9535):
                self.a.h('483d'+d(STORE_LBA));self.a.r('0f82','check_banks_s')
                self.a.h('483d'+d(STORE_LBA+384));self.a.r('0f82','blk_write_ok')
                self.a.l('check_banks_s')
                for i in (0,1):
                    start=BANK+512*i
                    self.a.h('483d'+d(start));self.a.r('0f82','xm_bank_end')
                    self.a.h('483d'+d(start+MAX_PACK//512));self.a.r('0f82','blk_write_ok')
                self.a.l('xm_bank_end')
            self.a.h(s)
    original=frames.emit
    reg=registry.emit
    def records(a,modulus):
        if frames.emit is not build:return reg(a,modulus)
        return reg(CatalogLayer(a),modulus)
    def build(a,*args,**kwargs):
        # The legacy default counts one PT of arena leases. A pair of
        # private record tables can hold another 512 physical leases.
        if args==(434,):args=(2290,)
        if not args and not kwargs:args=(2290,)
        original(Extent(a),*args,**kwargs)
        decoder(a);storage(a);mapping(a);growth(a);channels(a);vault(a)
    with patch.object(work43d,"original",lambda a:ata(Banks(a))),patch.object(nd,'END',END_M),patch.object(frames,'emit',build),patch.object(registry,'emit',records):
        yield

def growth(a):
    # Called with the resident root active, under the existing service ticket.
    # Slot 63 is a transient zeroing alias, never exposed at CPL3.
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(c,n='panic'):j('0f'+c,n)
    def alias(op):
        h('ba3f000000 498dbf'+d(0x23000)+'498db7'+d(abi.PTA));call(op)
        h('4885c0');br('85')
    # Interleave primary and rollback leases so even a half-pair failure
    # can unwind in reverse order. RBX is the current physical page index.
    L('xn_leaf');h('89d8 89da d1e8 83e201 c1e209 01d0 498d84c7'+d(TABLE_N+65*8)+'c3')
    L('xn_resize');h('53 55 4154 4155 4156 4889eb 4801dd 418b9f'+d(PAGES_N)+'4189dc 4531ed')
    L('xn_more');h('39eb');br('83','xn_less')
    h('ba3f000000');call('frame_alloc');h('4885c0');br('84','xn_unwind')
    h('4989c6');alias('vm_unmap')
    call('xn_leaf');h('48833800');br('85')
    h('48ba0700000000000080 4c09f2 488910 ffc3');j('e9','xn_more')
    L('xn_unwind');h('4489e5 49c7c5f4ffffff')
    L('xn_less');h('39eb');br('86','xn_ready')
    h('ffcb');call('xn_leaf')
    h('8b08 81e100f0ffff');br('84')
    h('48c70000000000');alias('vm_map')
    h('ba3f000000');call('frame_free');j('e9','xn_less')
    L('xn_ready');h('41899f'+d(PAGES_N)+'4c89e8 415e415d415c5d5bc3')


def channels(a):
    # The service owns both page tables. Grow to a count of contiguous
    # lanes and roll back only new frames when an allocation fails.
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def alias(op):
        h('ba3f000000 498dbf'+d(0x23000)+'498db7'+d(abi.PTA));call(op)
        h('4885c0');j('0f85','panic')
    L('channels_s');h('53 55 4154 4155 4156 6bed60 418b9f'+d(NET_COUNT)+'4189dc 4531ed')
    L('next_s');h('39eb');j('0f83','reduce_s')
    h('ba3f000000');call('frame_alloc');h('4885c0');j('0f84','unwind_s')
    h('4989c6');alias('vm_unmap')
    h('4983bcdf'+d(NET_PT)+'00');j('0f85','panic')
    h('48ba0700000000000080 4c09f2 498994df'+d(NET_PT)+'ffc3');j('e9','next_s')
    L('unwind_s');h('4489e5 49c7c5f4ffffff')
    L('reduce_s');h('39eb');j('0f86','ready_s')
    h('ffcb 418b8cdf'+d(NET_PT)+'81e100f0ffff');j('0f84','panic')
    h('49c784df'+d(NET_PT)+'00000000');alias('vm_map')
    h('ba3f000000');call('frame_free');j('e9','reduce_s')
    L('ready_s');h('41899f'+d(NET_COUNT)+'4c89e8 415e415d415c5d5bc3')

def vault(a):
    # The browser has no sector or buffer argument. Both banks and the
    # copy boundary are supervisor constants. Verify a complete record
    # before selecting the newest generation. Hash includes the generation.
    h,j,L=a.h,a.r,a.l
    def call(n):j('e8',n)
    def br(c,n='vault_fail'):j('0f'+c,n)
    def go(n):j('e9',n)
    def check():h('4885c0');br('85')
    def digest():h('4889d9 ba'+d(BANK_SIZE-32)+'4d8d87'+d(VAULT+2*BANK_SIZE));call('n_sha256')
    magic=b'PZSTORE3'.hex()
    L('profile_s')
    h('53 55 4154 4155 4156 b8'+d(STORE_LBA)+'b980010000 498d97'+d(VAULT));call('cat_read');check()
    h('4531e4 4531ed')
    for i in [0,1]:
        skip='bank_skip_s'+str(i)
        h('498d9f'+d(VAULT+i*BANK_SIZE)+'48b8'+magic+'483903');br('85',skip)
        h('4c396308');br('86',skip)
        digest()
        h('488db3e07f0100 498dbf'+d(VAULT+2*BANK_SIZE)+'6a0459 f348a7');br('85',skip)
        h('4c8b6308 4989dd');L(skip)
    h('81fd14010000');br('84','save_s')
    h('498dbf'+d(EXTRA)+'31c0 b900300000 f348ab 4d85ed');br('84','blank_s')
    h('4c89ee 498dbf'+d(EXTRA)+'b900300000 f348a5');go('vault_ok')
    L('blank_s')
    h('498dbf'+d(VAULT)+'b900600000 f348af');br('85')
    from legacy44ae5 import legacy
    legacy(a,VAULT,EXTRA)
    L('save_s')
    h('49ffc4');br('84')
    h('498d9f'+d(VAULT)+'4939dd');br('85','first_s')
    h('4881c300800100')
    L('first_s')
    h('498db7'+d(EXTRA)+'4889df b900300000 f348a5 48b8'+magic+'488903 4c896308')
    digest()
    h('498db7'+d(VAULT+2*BANK_SIZE)+'488dbbe07f0100 6a0459 f348a5')
    h('4889da 4889d8 4c29f8 2d'+d(VAULT)+'c1e809 05'+d(STORE_LBA)+'b9c0000000')
    call('cat_write');check();call('blk_flush');check()
    L('vault_ok');h('31c0');go('vault_end')
    L('vault_fail');h('6afb58')
    L('vault_end');h('50 498dbf'+d(VAULT)+'31c0 b900620000 f348ab 58415e415d415c5d5bc3')
