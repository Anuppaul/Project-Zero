"""R31-L signed release state machine: native literal x86-64 only.

rel_run(RCX=0 boot/1 install/2 update/3 rollback), R15 manager-owned
aligned context. Success RAX=0, RCX authenticated exact readback buffer,
RDX actual EFI length, R8 version. Errors nonzero RAX. Public entry preserves
nonvolatile GPRs. rel_read/rel_write/rel_flush are manager BlockIO wrappers.
rel_v1 and rel_v2 are immutable 2 MiB buffers: exact EFI file plus zero padding.
Python supplies only byte layout, labels and fixed sizes.
"""
import struct
SLOT_BYTES=0x200000
SLOT_LBAS=(100016,104112)
META_LBAS=(100001,100002)
MAGIC=b'PZREL001'
CTL=0x1000; OP=CTL+8; GEN=CTL+16; ACTIVE=CTL+24; PREV=CTL+32
CHOSEN=CTL+40; VALID=CTL+48; DIRTY=CTL+56; PHASE=CTL+64; RESULT=CTL+72
GEN0=CTL+80; GEN1=CTL+88; NEXT=CTL+96; COPY=CTL+104; BAD_PAYLOAD=CTL+112
META0=0x1200; META1=0x1400; WORK=0x1600; READBACK=0x1800; PAYLOAD=0x2000
# Record qwords: magic, generation, active version, previous version,
# their 3 bitwise complements, copy index, FNV1a checksum, then zero padding.
# Generation 1 only 1/0; later active/previous opposites. FNV detects damage,
# not authenticity; payload authority is byte-exact.
def emit(a,sizes):
    assert len(sizes)==2 and all(0<n<=SLOT_BYTES for n in sizes)
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n&0xffffffff).hex()
    def q(n):return struct.pack('<Q',n&0xffffffffffffffff).hex()
    def go(name):j('e9',name)
    def br(cc,name):j('0f'+cc,name)
    def call(name):j('e8',name)
    def test(name):h('4885c0');br('85',name)
    def get(off):h('498b87'+d(off))
    def put(off):h('498987'+d(off))
    def set_(off,n):h('49c787'+d(off)+d(n))
    def cmp_(off,n):h('4983bf'+d(off)+f'{n&255:02x}')
    def lea8(off):h('4d8d87'+d(off))
    def lea1(off):h('498d8f'+d(off))
    def lea6(off):h('498db7'+d(off))
    def lea7(off):h('498dbf'+d(off))
    def clear(off,n):lea7(off);h('31c0 b9'+d(n//8)+' fc f348ab')
    def err(n):h('48c7c0'+d(n))
    def phase(n,label):set_(PHASE,n);L(label);h('90')
    def read(lba,buf,count):
        h('b9'+d(lba)+' ba'+d(count));lea8(buf);call('rel_read')
    def meta_write():
        get(COPY);h('8d88'+d(META_LBAS[0])+' ba00020000');lea8(WORK);call('rel_write')
    def meta_read():
        get(COPY);h('8d88'+d(META_LBAS[0])+' ba00020000');lea8(READBACK);call('rel_read')

    L('rel_run')
    h('53 56 57 4154 4155 4156 4883ec28 4989cc')
    clear(CTL,4096)
    h('48b8'+b'PZRELC01'.hex());put(CTL);h('4d89a7'+d(OP))
    h('4983fc03');br('87','rel_bad_arg')
    # Inspect both complete metadata sectors before deciding.
    for i,off in enumerate((META0,META1)):
        read(META_LBAS[i],off,512);test('rel_return')
        lea1(off);h('ba'+d(i));call('rel_scan')
        h('4885c0');br('84',f'rel_scan_next_{i}')
        h('49ff87'+d(DIRTY));h('4883f801');br('85',f'rel_scan_next_{i}')
        h('49838f'+d(VALID)+f'{1<<i:02x}')
        get(off+8);put(GEN0+i*8)
        L(f'rel_scan_next_{i}')
    L('rel_pick')
    get(GEN0);h('493b87'+d(GEN1));br('82','rel_pick1')
    h('4885c0');br('84','rel_none')
    h('498db7'+d(META0));set_(CHOSEN,0);go('rel_pick_common')
    L('rel_pick1');get(GEN1)
    h('498db7'+d(META1));set_(CHOSEN,1)
    L('rel_pick_common')
    put(GEN);h('488b4610');put(ACTIVE);h('488b4618');put(PREV)
    get(ACTIVE);h('4889c1');call('rel_verify_slot')
    h('4883f8b6');br('84','rel_pick_reject')
    test('rel_return');go('rel_have')
    L('rel_pick_reject')
    cmp_(CHOSEN,0);br('85','rel_reject1')
    set_(GEN0,0);h('49838f'+d(BAD_PAYLOAD)+'01');go('rel_pick')
    L('rel_reject1')
    set_(GEN1,0);h('49838f'+d(BAD_PAYLOAD)+'02');go('rel_pick')
    L('rel_none')
    set_(GEN,0);set_(ACTIVE,0);set_(PREV,0);set_(CHOSEN,-1)
    cmp_(OP,1);br('85','rel_bad_record')
    cmp_(DIRTY,0);br('85','rel_bad_record')
    # A zero-metadata interrupted install may retry; no dirty metadata cleared.
    set_(NEXT,1);go('rel_prepare_payload')
    L('rel_have')
    cmp_(OP,0);br('84','rel_success')
    cmp_(OP,1);br('84','rel_exists')
    # Never make a newer rejected record valid before a new commit.
    cmp_(BAD_PAYLOAD,0);br('85','rel_bad_record')
    # Reject exhausted generations BEFORE touching any payload.
    get(GEN);h('48b9'+q(0x7fffffffffffffff)+' 4839c8');br('83','rel_overflow')
    cmp_(OP,2);br('85','rel_rollback')
    cmp_(ACTIVE,1);br('85','rel_exists')
    set_(NEXT,2);go('rel_prepare_payload')
    L('rel_rollback')
    cmp_(PREV,0);br('84','rel_no_previous')
    get(PREV);put(NEXT);h('4889c1');call('rel_verify_slot');test('rel_return')
    go('rel_verified')
    L('rel_prepare_payload')
    get(NEXT);h('4889c1');call('auth_version');test('rel_return')
    get(NEXT);h('4889c1 4883f801');br('85','rel_auth_media2')
    j('488d15','rel_v1');go('rel_auth_media')
    L('rel_auth_media2');j('488d15','rel_v2')
    L('rel_auth_media');call('n_release_signature');test('rel_return')
    get(NEXT);h('4883f801');br('85','rel_write2')
    h('b9'+d(SLOT_LBAS[0])+' ba'+d(SLOT_BYTES));j('4c8d05','rel_v1');go('rel_write_payload')
    L('rel_write2')
    h('b9'+d(SLOT_LBAS[1])+' ba'+d(SLOT_BYTES));j('4c8d05','rel_v2')
    L('rel_write_payload')
    call('rel_write');test('rel_return')
    phase(1,'rel_phase_payload_written')
    call('rel_flush');test('rel_return')
    phase(2,'rel_phase_payload_flushed')
    get(NEXT);h('4889c1');call('rel_verify_slot');test('rel_return')
    L('rel_verified')
    phase(3,'rel_phase_payload_verified')
    # Construct new full canonical metadata copy in private scratch.
    # Previous good copy remains untouched until publication is durable.
    clear(WORK,512)
    h('48b8'+MAGIC.hex());put(WORK)
    get(GEN);h('83e001');put(COPY);put(WORK+56)
    get(GEN);h('48ffc0');put(WORK+8);h('48f7d0');put(WORK+32)
    get(NEXT);put(WORK+16);h('48f7d0');put(WORK+40)
    get(ACTIVE);put(WORK+24);h('48f7d0');put(WORK+48)
    lea6(WORK);h('b940000000');call('rel_hash');put(WORK+64)
    meta_write();test('rel_return')
    phase(4,'rel_phase_record_written')
    call('rel_flush');test('rel_return')
    phase(5,'rel_phase_record_flushed')
    meta_read();test('rel_return')
    lea6(WORK);lea7(READBACK);h('b940000000 fc f348a7');br('85','rel_bad_record')
    phase(6,'rel_phase_record_verified')
    # Commit native RAM control fields only after durable exact readback.
    get(WORK+8);put(GEN)
    get(WORK+16);put(ACTIVE)
    get(WORK+24);put(PREV)
    get(COPY);put(CHOSEN)
    L('rel_success')
    get(ACTIVE);h('4989c0 4883f801');br('85','rel_success2')
    h('ba'+d(sizes[0]));go('rel_success_common')
    L('rel_success2');h('ba'+d(sizes[1]))
    L('rel_success_common');lea1(PAYLOAD);h('31c0');go('rel_return')
    L('rel_bad_record');err(-74);go('rel_return')
    L('rel_bad_arg');err(-22);go('rel_return')
    L('rel_exists');err(-17);go('rel_return')
    L('rel_overflow');err(-75);go('rel_return')
    L('rel_no_previous');err(-2)
    L('rel_return');put(RESULT);h('4883c428 415e 415d 415c 5f 5e 5b c3')

    # RCX version; raw I/O error or -74 for exact byte mismatch.
    L('rel_verify_slot')
    h('4883ec38 48894c2420');call('auth_version')
    test('rel_verify_done')
    h('488b4c2420 4883f901');br('85','rel_verify2')
    h('b9'+d(SLOT_LBAS[0])+' ba'+d(SLOT_BYTES));lea8(PAYLOAD);call('rel_read');test('rel_verify_done')
    j('488d35','rel_v1');go('rel_verify_bytes')
    L('rel_verify2')
    h('4883f902');br('85','rel_verify_bad')
    h('b9'+d(SLOT_LBAS[1])+' ba'+d(SLOT_BYTES));lea8(PAYLOAD);call('rel_read');test('rel_verify_done')
    j('488d35','rel_v2')
    L('rel_verify_bytes')
    lea7(PAYLOAD);h('b9'+d(SLOT_BYTES//8)+' fc f348a7');br('85','rel_verify_bad')
    h('488b4c2420');h('498d97'+d(PAYLOAD));call('n_release_signature')
    h('4885c0');br('84','rel_verify_done')
    err(-13);go('rel_verify_done')
    L('rel_verify_bad');err(-74)
    L('rel_verify_done');h('4883c438 c3')

    # Canonical record validator RCX record, RDX physical copy index.
    # Return 0 completely zero, 1 valid, 2 nonzero invalid.
    L('rel_scan')
    h('4883ec08 4989c9 4989d2 4889cf 31c0 b940000000 fc f348af')
    br('84','rel_scan_empty')
    h('48b8'+MAGIC.hex()+' 493901');br('85','eng_scan_bad')
    h('4d8b5908 4d85db');br('8e','eng_scan_bad') # generation positive signed
    h('4c89d8 48f7d0 49394120');br('85','eng_scan_bad')
    h('498d43ff 83e001 4c39d0');br('85','eng_scan_bad')
    h('4d395138');br('85','eng_scan_bad')
    h('498b4110 4883f801');br('82','eng_scan_bad')
    h('4883f802');br('87','eng_scan_bad')
    h('4889c2 48f7d2 49395128');br('85','eng_scan_bad')
    h('498b5118 4889d1 48f7d1 49394930');br('85','eng_scan_bad')
    h('4983fb01');br('85','rel_scan_later')
    h('4883f801');br('85','eng_scan_bad')
    h('4885d2');br('85','eng_scan_bad');go('rel_scan_shape')
    L('rel_scan_later')
    h('4883fa01');br('82','eng_scan_bad')
    h('4883fa02');br('87','eng_scan_bad')
    h('4801d0 4883f803');br('85','eng_scan_bad')
    L('rel_scan_shape')
    h('4c89ce b940000000');call('rel_hash')
    h('49394140');br('85','eng_scan_bad')
    h('498d7948 31c0 b937000000 fc f348af');br('85','eng_scan_bad')
    h('b801000000');go('eng_scan_done')
    L('rel_scan_empty');h('31c0');go('eng_scan_done')
    L('eng_scan_bad');h('b802000000')
    L('eng_scan_done');h('4883c408 c3')
    # FNV-1a u64 over RSI/RCX; private, preserves R9 pointer.
    L('rel_hash')
    h('48b8'+q(0xcbf29ce484222325)+' 49b8'+q(0x100000001b3)+' 4885c9');br('84','rel_hash_done')
    L('rel_hash_loop');h('0fb616 4831d0 490fafc0 48ffc6 48ffc9');br('85','rel_hash_loop')
    L('rel_hash_done');h('c3')

def emit_signatures(a, sizes, moduli, signatures):
    """RCX version, RDX exact EFI pointer; native RSA/SHA verification."""
    assert len(moduli)==len(signatures)==len(sizes)==2
    assert all(len(x)==256 for x in (*moduli,*signatures))
    h,L,j=a.h,a.l,a.r
    L('n_release_signature')
    h('4883ec28 4883f901');j('0f85','n_release_signature2')
    h('4889d1 ba'+struct.pack('<I',sizes[0]).hex())
    j('4c8d05','n_signature1');j('4c8d0d','n_release_modulus1')
    j('e9','n_release_signature_check')
    L('n_release_signature2')
    h('4883f902');j('0f85','n_release_signature_bad')
    h('4889d1 ba'+struct.pack('<I',sizes[1]).hex())
    j('4c8d05','n_signature2');j('4c8d0d','n_release_modulus2')
    L('n_release_signature_check');j('e8','n_verify');h('4883c428 c3')
    L('n_release_signature_bad');h('48c7c0b6ffffff 4883c428 c3')
    while len(a.raw)%16:h('90')
    for i in range(2):
        L('n_release_modulus'+str(i+1));a.raw.extend(moduli[i])
        L('n_signature'+str(i+1));a.raw.extend(signatures[i])
