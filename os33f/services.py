"""R33-F native SDK service dispatcher with authenticated sixteen-slot loader receipts."""
from pathlib import Path
import hashlib, struct
from registry_abi import C,S
ROOT=Path(__file__).resolve().parents[1]
USER=0x8000000000
DATA=USER+0x1000
SCHED=0x373000
RECORD=0x374000
ROOTS=0x375000
STEP=0x7000
LOAD=C
SERVICE=S
MAGIC=b'PZASVC01'
SCHED_MAGIC=b'PZAPSC01'
LOAD_MAGIC=b'PZLOAD01'
CAT='ce8c9ebfff8b1e89d1d2f74dae8dfc00691c14ebd0492d7fdd8a03f46eb9b672'
PINS={106:(331,'a4370c87ee9fafeac8869c5308c69430efab32082055e22288309df691a20b22'),232:(73,'a3cb029a3842dfad66f7cb0cf7920b0910f6be86af2c363b82c6ff3e627278ca')}
RIGHTS=(5,6,0)
SAMPLE='Zero বাংলা'.encode('utf-8')
NUMBERS=(0,1,2,0xffffffff,0xffffffff)
EXPECTED=(10,8589934593,0)
MASK=(1<<64)-1

def sdk_assets():
    raw=(ROOT/'r30w/expanded.pzc').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==CAT
    magic,version,count,total,reserved=struct.unpack_from('<8s4I',raw)
    cursor=24+56*count
    assert (magic,version,count,total,reserved)==(b'PZCAT01\0',1,184,len(raw)-cursor,0)
    out={}
    for i in range(count):
        k,v,n,align,mode,z,digest=struct.unpack_from('<6I32s',raw,24+i*56)
        data=raw[cursor:cursor+n];cursor+=n
        assert len(data)==n
        if k in PINS:
            assert k not in out and (v,align,mode,z)==(1,16,0,0)
            assert PINS[k]==(n,hashlib.sha256(data).hexdigest())
            assert hashlib.sha256(data).digest()==digest
            out[k]=data
    assert cursor==len(raw) and set(out)==set(PINS)
    return out

def emit(a):
    """Emit function entrypoints and byte-identical, register-only SDK code."""
    h,L,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x&0xffffffff).hex()
    def br(cc,label='app_service_fatal'):j('0f'+cc,label)
    def go(label):j('e9',label)
    def call(label):j('e8',label)
    L('app_service_init')
    h('498d97'+d(SERVICE)+' 48833a00');br('85','app_service_init_bad')
    h('4889d7 31c0 b900020000 fc f348ab')
    h('48b8'+MAGIC.hex()+' 488902 31c0 c3')
    L('app_service_init_bad');h('48c7c0eaffffff c3')

    # R15 report, RBX scheduler, R14 selected record. All authentication
    # occurs before service counters, SDK access or publication.
    L('app_dispatch')
    h('55 4154 4155')
    h('498d87'+d(SCHED)+' 4839d8');br('85')
    h('48b8'+SCHED_MAGIC.hex()+' 483903');br('85')
    h('48837b0801');br('85')
    h('4c8b6310 4983fc10');br('83')
    h('4c89e1 48c1e108 498d87'+d(RECORD)+' 4801c8 4c39f0');br('85')
    h('49833e02');br('85')
    h('4c89e0');call('frame_root');h('493b4608');br('85')
    h('0f20da 4839d0');br('85')
    h('4989c5 4983fc02');br('82','sdk_root')
    h('4d89e5 49c1e511 48ba0000000001000000 4901d5')
    L('sdk_root')
    h('498d87'+d(LOAD)+' 48ba'+LOAD_MAGIC.hex()+' 483910');br('85')
    h('488b5008 4c0fa3e2');br('83') # admitted loader mask
    h('483b9388000000');br('85') # loader mask equals scheduler mask
    h('4c89e2 48c1e205 488d441040 48833801');br('85') # exact admitted receipt
    h('498d87'+d(SERVICE)+' 48ba'+MAGIC.hex()+' 483910');br('85')
    L('app_service_core')
    h('48ff4008 4c89e5 48c1e506 488dac28'+d(0x100)+' 48ff4500')
    # Rights come only from the supervisor-owned authenticated loader receipt.
    h('498b4650 4883e820 4883f802');br('87','app_service_unknown')
    # Read only the authenticated native loader receipt for this subject.
    h('4c89e2 48c1e205 498d8c17'+d(LOAD+64))
    h('8b5108 480fa3c2');br('83','app_service_denied')
    h('4883f802');br('84','app_service_publish')
    # Full unsigned range validation. Count for sum is in u32 elements.
    # Only this slot's own physical data page is passed to the native SDK.
    h('498b7e68 498b7660 4881ff00100000');br('87','app_service_invalid')
    h('b900100000 4829f9 4883f801');br('84','app_service_sum')
    h('4839ce');br('87','app_service_invalid')
    h('498dbc3d00400000');call('app_sdk106')
    h('4885c0');br('88','app_service_sdk_error')
    h('48ff4508');go('app_service_finish')
    L('app_service_sum')
    h('40f6c703');br('85','app_service_invalid')
    h('48c1e902 4839ce');br('87','app_service_invalid')
    h('498dbc3d00400000');call('app_sdk232')
    h('4885c0');br('88','app_service_sdk_error')
    h('48ff4510');go('app_service_finish')
    L('app_service_publish')
    h('49837e6000');br('85','app_service_invalid')
    h('498b4668 48894538 48ff4518 31c0');go('app_service_finish')
    L('app_service_denied');h('48ff4520 48c7c0f3ffffff');go('app_service_finish')
    L('app_service_invalid');h('48c7c0eaffffff');go('app_service_sdk_error')
    L('app_service_unknown');h('48c7c0daffffff') # scheduler normally owns unknown
    L('app_service_sdk_error');h('48ff4528')
    L('app_service_finish');h('48894530 49894650 415d 415c 5d c3')
    L('app_service_fatal');go('panic')
    entries=sdk_assets()
    for i in (106,232):
        while len(a.raw)%16:a.h('90')
        L(f'app_sdk{i}');a.raw.extend(entries[i])

