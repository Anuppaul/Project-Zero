"""R31-O-C counter-bound policy experiment derived from R31-N authority.py.
Single-writer, disposable lab with an externally enrolled counter starting at
one. Never define or reset an index here. This variant requires counter_read
and counter_increment, with no highest-epoch fallback.
"""
import anchor_select
import struct

AUTH_BASE=0x220000
AUTH_STATE_BYTES=0x224000
AUTH_EPOCH=AUTH_BASE
AUTH_MASK=AUTH_BASE+8
AUTH_PREFERRED=AUTH_BASE+16
AUTH_SLOT_A=AUTH_BASE+24
AUTH_SLOT_B=AUTH_BASE+32
AUTH_PHASE=AUTH_BASE+40
AUTH_RESULT=AUTH_BASE+48
AUTH_BUF_A=AUTH_BASE+0x200
AUTH_BUF_B=AUTH_BASE+0x400
AUTH_WORK=AUTH_BASE+0x600
AUTH_READBACK=AUTH_BASE+0x800
AUTH_LBAS=(100003,100004)
HEADER_BYTES=128
RECORD_BYTES=512
SIGNATURE_BYTES=256
MAGIC=b'PZNKEY01'
POLICIES=((1,1),(3,2),(2,2))

def emit(a,root_modulus,records,signer_fingerprints):
    assert len(root_modulus)==256 and len(signer_fingerprints)==64
    assert len(records)==3 and all(len(x)==512 for x in records)
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n&0xffffffff).hex()
    def br(cc,label):j('0f'+cc,label)
    def go(label):j('e9',label)
    def call(label):j('e8',label)
    def test(label):h('4885c0');br('85',label)
    def get(off):h('498b87'+d(off))
    def put(off):h('498987'+d(off))
    def set_(off,n):h('49c787'+d(off)+d(n))
    def cmp_(off,n):h('4983bf'+d(off)+f'{n&255:02x}')
    def lea1(off):h('498d8f'+d(off))
    def lea8(off):h('4d8d87'+d(off))
    def lea7(off):h('498dbf'+d(off))
    def lea6(off):h('498db7'+d(off))
    def err(n):h('48c7c0'+d(n))
    def prologue():h('53 56 57 4883ec20 fc')
    def epilogue():h('4883c420 5f 5e 5b c3')
    def io_lba():
        # RSI = validated epoch. LBA = 100003 + ((epoch-1)&1).
        h('4889f1 48ffc9 83e101 81c1'+d(AUTH_LBAS[0])+' ba00020000')

    # RCX=mode (0 boot, 1 install, 2 update, 3 rollback, 4 rotate, 5 revoke).
    # Return zero success, negative/EFI nonzero failure. R15 always preserved.
    L('auth_init');prologue();h('4889cb')
    lea7(AUTH_BASE);h('31c0 b980010000 f348ab') # clear 0xc00-byte context
    h('4883fb05');br('87','auth_init_arg')
    for i,off in enumerate((AUTH_BUF_A,AUTH_BUF_B)):
        h('b9'+d(AUTH_LBAS[i])+' ba00020000');lea8(off);call('rel_read')
        test('auth_init_done')
        lea1(off);h('ba'+d(i));call('auth_scan')
        h('4885c0');br('88','auth_init_done')
        put(AUTH_SLOT_A+i*8)
    # Read only after both signed slots have been checked. The counter
    # returns in RDX. A missing counter or a read error grants no rights.
    call('counter_read');test('auth_init_done')
    h('4989d0')
    # Exact valid epoch pairs: (0,0) only virgin install, (1,0),
    # (1,2), (3,2). No acceptance of a missing predecessor at epoch 2/3.
    cmp_(AUTH_SLOT_A,0);br('85','auth_init_has_a')
    cmp_(AUTH_SLOT_B,0);br('85','auth_init_corrupt')
    h('4883fb01');br('85','auth_init_denied')
    h('4983f801');br('85','auth_init_denied')
    j('488d0d','n_trust_epoch1');h('ba01000000');call('auth_publish')
    go('auth_init_done')
    L('auth_init_has_a')
    h('498b8f'+d(AUTH_SLOT_A)+' 498b97'+d(AUTH_SLOT_B))
    call('anchor_select')
    h('4885c0');br('88','auth_init_denied')
    h('4883f802');br('85','auth_init_select_a')
    lea1(AUTH_BUF_B);go('auth_init_select')
    L('auth_init_select_a');lea1(AUTH_BUF_A)
    L('auth_init_select');call('auth_commit_state')
    # Lifecycle operations are single-step and non-replayable.
    h('4883fb01');br('84','auth_init_require1')
    h('4883fb04');br('84','auth_init_require1')
    h('4883fb05');br('84','auth_init_require2')
    go('auth_init_ok')
    L('auth_init_require1');cmp_(AUTH_EPOCH,1);br('85','auth_init_denied')
    go('auth_init_ok')
    L('auth_init_require2');cmp_(AUTH_EPOCH,2);br('85','auth_init_denied')
    L('auth_init_ok');h('31c0');go('auth_init_done')
    L('auth_init_arg');err(-22);go('auth_init_done')
    L('auth_init_corrupt');err(-74);go('auth_init_done')
    L('auth_init_denied');err(-13)
    L('auth_init_done');put(AUTH_RESULT)
    # Ensure a rejected init cannot accidentally leave an authorization token.
    h('4885c0');br('84','auth_init_return')
    set_(AUTH_EPOCH,0);set_(AUTH_MASK,0);set_(AUTH_PREFERRED,0)
    L('auth_init_return');epilogue()

    # RCX=version (1 release signer A, 2 release signer B). No disk mutation.
    L('auth_version')
    cmp_(AUTH_EPOCH,1);br('82','auth_version_denied')
    cmp_(AUTH_EPOCH,3);br('87','auth_version_denied')
    h('4883f901');br('84','auth_version_a')
    h('4883f902');br('85','auth_version_denied')
    get(AUTH_MASK);h('a802');br('84','auth_version_denied');h('31c0 c3')
    L('auth_version_a');get(AUTH_MASK);h('a801');br('84','auth_version_denied')
    h('31c0 c3')
    L('auth_version_denied');err(-13);h('c3')

    # RCX=mode 4/5; RDX=active release verified by rel_run(0).
    # Transition requires the existing active release remain authorized by
    # the candidate policy. Publish through alternate copy with flush/readback.
    L('auth_transition');prologue()
    h('4883f904');br('84','auth_rotate')
    h('4883f905');br('85','auth_transition_bad_arg')
    cmp_(AUTH_EPOCH,2);br('85','auth_transition_denied')
    h('4883fa02');br('85','auth_transition_denied')
    j('488d0d','n_trust_epoch3');h('ba03000000');go('auth_transition_publish')
    L('auth_rotate');cmp_(AUTH_EPOCH,1);br('85','auth_transition_denied')
    h('4883fa01');br('85','auth_transition_denied')
    j('488d0d','n_trust_epoch2');h('ba02000000')
    L('auth_transition_publish');call('auth_publish');go('auth_transition_done')
    L('auth_transition_bad_arg');err(-22);go('auth_transition_done')
    L('auth_transition_denied');err(-13)
    L('auth_transition_done');put(AUTH_RESULT)
    h('4885c0');br('84','auth_transition_return')
    set_(AUTH_EPOCH,0);set_(AUTH_MASK,0);set_(AUTH_PREFERRED,0)
    L('auth_transition_return');epilogue()

    # Private: RCX candidate record, RDX expected epoch. Candidate bytes
    # copied into aligned private work area; authenticate before ANY write.
    L('auth_publish');prologue();h('4889cb 4889d6')
    set_(AUTH_PHASE,0)
    h('4883fe01');br('82','auth_publish_invalid')
    h('4883fe03');br('87','auth_publish_invalid')
    # Save epoch in RBX; source moves to RSI for native copy.
    h('4889d8 4889f3 4889c6');lea7(AUTH_WORK);h('b940000000 f348a5')
    # RSI is destination-independent epoch, RBX holds it across scan.
    lea1(AUTH_WORK);h('4889da 48ffca 83e201');call('auth_scan')
    h('4839d8');br('85','auth_publish_invalid')
    # Revalidate immediately before the first disk mutation.
    call('counter_read');test('auth_publish_done')
    h('4883fb01');br('84','auth_install_baseline')
    h('493b97'+d(AUTH_EPOCH));br('85','auth_publish_invalid')
    h('48ffc2 4839da');br('85','auth_publish_invalid')
    go('auth_stage')
    L('auth_install_baseline');h('4883fa01');br('85','auth_publish_invalid')
    L('auth_stage');h('4889de')
    io_lba();lea8(AUTH_WORK);call('rel_write');test('auth_publish_done')
    set_(AUTH_PHASE,1);L('auth_phase_written');h('90')
    call('rel_flush');test('auth_publish_done')
    set_(AUTH_PHASE,2);L('auth_phase_flushed');h('90')
    h('4889de');io_lba();lea8(AUTH_READBACK);call('rel_read')
    test('auth_publish_done')
    lea6(AUTH_WORK);lea7(AUTH_READBACK);h('b940000000 f348a7')
    br('85','auth_publish_invalid')
    set_(AUTH_PHASE,3);L('auth_phase_verified');h('90')
    # The target has been flushed and read back. Activation must be
    # conditional on the counter. A timeout never retries the increment.
    h('4883fb01');br('84','auth_confirm')
    call('counter_read');test('auth_publish_done')
    h('493b97'+d(AUTH_EPOCH));br('85','auth_publish_invalid')
    call('counter_increment');test('auth_publish_done')
    set_(AUTH_PHASE,4)
    L('auth_confirm');call('counter_read');test('auth_publish_done')
    h('4839da');br('85','auth_publish_invalid')
    set_(AUTH_PHASE,5)
    lea1(AUTH_READBACK);call('auth_commit_state')
    h('31c0');go('auth_publish_done')
    L('auth_publish_invalid');err(-74)
    L('auth_publish_done');epilogue()

    # Private leaf: RCX verified record pointer; commit memory only.
    L('auth_commit_state')
    h('488b4108');put(AUTH_EPOCH)
    h('488b4110');put(AUTH_MASK)
    h('488b4118');put(AUTH_PREFERRED)
    h('31c0 c3')

    # RCX record, RDX physical slot index. Return epoch 1..3, 0 all-zero,
    # or -74 invalid. Public keys/fingerprints immutable; no root bypass.
    L('auth_scan');prologue();h('4889cb 4889d6 4889df 31c0 b940000000 f348af')
    br('84','auth_scan_empty')
    h('48b8'+MAGIC.hex()+' 483903');br('85','auth_scan_invalid')
    h('488b4308 4883f801');br('82','auth_scan_invalid')
    h('4883f803');br('87','auth_scan_invalid')
    h('4889c1 48ffc9 83e101 4839f1');br('85','auth_scan_invalid')
    for off,value in ((32,1),(40,2),(48,0),(56,0)):
        h('48837b'+f'{off:02x}{value:02x}');br('85','auth_scan_invalid')
    h('4883f801');br('84','auth_scan_policy1')
    h('4883f802');br('84','auth_scan_policy2')
    for epoch,(mask,preferred) in ((3,POLICIES[2]),(1,POLICIES[0]),(2,POLICIES[1])):
        L(f'auth_scan_policy{epoch}')
        h('48837b10'+f'{mask:02x}');br('85','auth_scan_invalid')
        h('48837b18'+f'{preferred:02x}');br('85','auth_scan_invalid')
        go('auth_scan_bind')
    L('auth_scan_bind')
    h('488d7b40');j('488d35','n_signer_fingerprints')
    h('b908000000 f348a7');br('85','auth_scan_invalid')
    h('488dbb80010000 31c0 b910000000 f348af');br('85','auth_scan_invalid')
    h('4889d9 ba80000000 4c8d8380000000');j('4c8d0d','n_root_modulus')
    call('n_verify');test('auth_scan_invalid')
    h('488b4308');go('auth_scan_done')
    L('auth_scan_empty');h('31c0');go('auth_scan_done')
    L('auth_scan_invalid');err(-74)
    L('auth_scan_done');epilogue()
    # Immutable byte literals. Align each as firmware-readable data.
    while len(a.raw)%16:h('90')
    L('n_root_modulus');a.raw.extend(root_modulus)
    L('n_signer_fingerprints');a.raw.extend(signer_fingerprints)
    for i,record in enumerate(records,1):
        L(f'n_trust_epoch{i}');a.raw.extend(record)

    anchor_select.emit(a)
