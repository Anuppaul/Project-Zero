"""R31-K literal user packages and authority-mediated native SDK service."""
from pathlib import Path
import hashlib, struct
ROOT=Path(__file__).resolve().parents[1]
USER=0x8000000000
DATA=USER+0x1000
SCHED=0x373000
RECORD=0x374000
ROOTS=0x375000
STEP=0x7000
LOAD=0x38a000
SERVICE=0x38c000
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

def _program(i,mode='fault'):
    """Literal user programs, separate diagnostic success and failure IPs."""
    if mode=='timeout':mode='budget'
    assert i in range(3) and mode in ('fault','budget','calls')
    if i==2 and mode=='budget':
        return bytes.fromhex('f390 ebfc'),0,0
    if i==2 and mode=='calls':
        return bytes.fromhex('b801000000 cd80 ebf7'),0,0
    b=bytearray();failures=[];rel_data=None;success=None
    def h(s):b.extend(bytes.fromhex(s))
    def d(x):b.extend(struct.pack('<I',x&0xffffffff))
    def q(x):b.extend(struct.pack('<Q',x&MASK))
    def check(value):
        if -128<=value<=127:h('4883f8');h(f'{value&255:02x}')
        else:h('48ba');q(value);h('4839d0')
        h('75');failures.append(len(b));h('00')
    def call(op,offset,amount):
        h('b8');d(op);h('ba');d(offset);h('b9');d(amount);h('cd80')
    def finish(value):
        h('48ba');q(value);h('b802000000 cd80')
    def copy_inline(size):
        nonlocal rel_data
        h('48bf');q(DATA);h('488d35');rel_data=len(b);d(0)
        h('b9');d(size);h('f3a4')
    def publish():
        h('4889c2 31c9 b822000000 cd80');check(0)
    blob=b''
    if i==0:
        blob=SAMPLE;copy_inline(len(blob));h('c607ff')
        # Malformed UTF-8 and one byte crossing the private data page.
        call(0x20,len(blob),1);check(-84)
        call(0x20,4095,2);check(-22)
        call(0x20,0,len(blob));check(EXPECTED[i]);publish();finish(EXPECTED[i])
    elif i==1:
        blob=struct.pack('<5I',*NUMBERS);copy_inline(len(blob))
        call(0x21,4092,2);check(-22)
        call(0x21,1,1);check(-22)
        call(0x21,0,len(NUMBERS));check(EXPECTED[i]);publish();finish(EXPECTED[i])
    else:
        # Apparent claimant and grant bitset in GPRs must not grant rights.
        h('31f6 bb05000000')
        call(0x20,0,0);check(-13)
        call(0x21,0,0);check(-13)
        call(0x22,99,0);check(-13)
        call(0x7f,0,0);check(-38)
        success=len(b);h('0f0b')
    bad=len(b);h('0f0b')
    for at in failures:
        disp=bad-(at+1);assert -128<=disp<=127
        b[at]=disp&255
    if rel_data is not None:
        struct.pack_into('<i',b,rel_data,len(b)-(rel_data+4))
    b.extend(blob)
    assert 0<len(b)<=160,(i,len(b))
    return bytes(b),success,bad

def package(i,mode='fault'):
    b,_,_=_program(i,mode)
    return struct.pack('<8s6I',b'PZAPP001',1,i,RIGHTS[i],len(b),0,0)+b+bytes(160-len(b))

def app2_success_offset(mode='fault'):
    return _program(2,mode)[1]

def rodata(a,base,mode='fault'):
    out=bytearray()
    for i in range(3):
        a.labels[f'app_package_{i}']=base+len(out);out.extend(package(i,mode))
    return bytes(out)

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
    h('4c8b6310 4983fc03');br('83')
    h('4c89e1 48c1e108 498d87'+d(RECORD)+' 4801c8 4c39f0');br('85')
    h('49833e02');br('85')
    h('4d69ec'+d(STEP)+' 4f8dac2f'+d(ROOTS)+' 4d3b6e08');br('85')
    h('0f20d8 4c39e8');br('85')
    h('498d87'+d(LOAD)+' 48ba'+LOAD_MAGIC.hex()+' 483910');br('85')
    h('488b5008 4c0fa3e2');br('83') # admitted loader mask
    h('483b9388000000');br('85') # loader mask equals scheduler mask
    h('4c89e2 48c1e205 488d441040 48833801');br('85') # exact admitted receipt
    h('498d87'+d(SERVICE)+' 48ba'+MAGIC.hex()+' 483910');br('85')
    L('app_service_core')
    h('48ff4008 4c89e5 48c1e506 488dac28'+d(0x100)+' 48ff4500')
    # Immutable admitted package's rights (header +16). No user field or
    # writable service state can expand them. Loader matched all 192 bytes.
    h('498b4650 4883e820 4883f802');br('87','app_service_unknown')
    h('4c89e2 4869d2c0000000');j('488d0d','app_package_0')
    h('4801d1 8b5110 480fa3c2');br('83','app_service_denied')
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

def main():
    for i in range(3):
        out=Path(__file__).parent/f'app{i}.pza';p=package(i)
        out.write_bytes(p)
        print(out.name,len(p),hashlib.sha256(p).hexdigest(),
              'code length',struct.unpack_from('<I',p,20)[0])
    b=package(2,'budget')
    (Path(__file__).parent/'app2-budget.pza').write_bytes(b)
    print('app2-budget.pza',len(b),hashlib.sha256(b).hexdigest())
    b=package(2,'calls')
    (Path(__file__).parent/'app2-calls.pza').write_bytes(b)
    print('app2-calls.pza',len(b),hashlib.sha256(b).hexdigest())
    for i,b in sdk_assets().items():print('SDK',i,len(b),hashlib.sha256(b).hexdigest())

if __name__=='__main__':main()
