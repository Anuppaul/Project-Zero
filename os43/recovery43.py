"""Literal UEFI recovery. Only a matching committed record can authorize repair."""
from native43 import abi,claim,patch,d,ROOT,sys
import boot42
from boot42 import manager,crypto

class Scan(manager.Bytes):
    # Continue the existing whole-disk scan with the second, role-specific ID.
    # The only marker comparison in the original enumeration is REP CMPSQ.
    def r(self,op,name):
        if 'check_rescue' not in self.labels and name=='rel_scan_next' and op=='0f85' and self.raw[-3:]==bytes.fromhex('f348a7'):
            super().r(op,'check_rescue')
        else:super().r(op,name)

def selector(pair,pin=None):
    a=Scan()
    with patch.object(manager,'MARKER',claim(pair,False)):manager.emit(a,0)
    assert sum(name=='check_rescue' for _,name in a.fix)==1
    h,L,r=a.h,a.l,a.r
    def call(n):r('e8',n)
    def go(n):r('e9',n)
    def j(cc,n='rescue_bad'):r('0f'+cc,n)
    def check(n='rescue_bad'):h('4885c0');j('85',n)
    def msg(n):r('488d0d',n);call('rel_receipt')
    def extent():
        h('89d9 c1e10c 81c1'+d(abi.LBA)+'ba'+d(abi.BANK)+'4d8d8700200000')
    def swap():
        # BlockIO, media ID and media pointer travel as one identity.
        for off in (16,24,32):
            for code,num in [('498b47',off),('498747',off+88),('498947',off)]:
                h(code+'%02x'%num)
    L('check_rescue');h('498db700020000');r('488d3d','copy_marker')
    h('b940000000 f348a7');j('85','rel_scan_next')
    h('49ff4760 498b4730 49894768 4c8b5008 4d895778 418b12 41895770')
    go('rel_scan_next')
    L('copy_marker');a.raw.extend(claim(pair,True))
    L('rel_run');h('53 56 57 4883ec30 fc')
    h('49837f6001');j('87')
    if pin is not None:
        assert len(pin)==32
        h('4c89e9');call('o_secure_gate');check();msg('secure_msg')
    # TCG2 -> SubmitCommand. Never enroll or extend the trust anchor here.
    h('41817e0c48010000');j('82')
    h('4983be4001000000');j('84')
    r('488d0d','tcg43');h('31d2 4d8d8700080000 41ff9640010000');check()
    call('read_nv');check()
    h('498db7100a0000 498dbf000d0000 6a0459 f348a5')
    h('31db 49c787400d000000000000')
    L('try_bank');extent();call('rel_read');check('next_bank')
    call('record');check('next_bank')
    h('4983bf400d000000');j('84','primary_ok')
    # The mirror was authenticated. Select the original target again, re-read
    # the exact claim and anchor and write only the matched bank. A second
    # failure leaves the archive untouched for the next cold boot.
    swap()
    # The inherited release wrappers deliberately exclude the claim LBA.
    # This single read uses the original handle and media ID. No write
    # wrapper gains access to the marker, ESP or partition table.
    h('498b4f10 418b5718 41b8'+d(100000)+'41b900020000')
    h('498d8700020000 4889442420 ff5118');check()
    h('498db700020000');r('488d3d','release_marker');h('6a4059 f348a7');j('85')
    call('same_nv');check()
    msg('repair_msg')
    L('repair_write');extent();call('rel_write');check()
    L('repair_flush');call('rel_flush');check()
    L('repair_read')
    h('498dbf00200000 31c0 b9'+d(abi.BANK//8)+'f348ab')
    extent();call('rel_read');check()
    call('record');check()
    call('same_nv');check();msg('restored_msg');go('chosen')
    L('primary_ok')
    h('49837f6001');j('84','chosen')
    msg('degraded_msg')
    L('chosen')
    h('498d8f00220000 418b9710200000 448d4301 31c0');go('rescue_return')
    L('next_bank');h('ffc3 83fb02');j('82','try_bank')
    h('4983bf400d000000');j('85')
    h('49837f6001');j('85')
    h('49c787400d000001000000 31db');swap();go('try_bank')
    L('rescue_bad');h('b801000000')
    L('rescue_return');h('4883c430 5f5e5b c3')

    L('read_nv');h('4883ec38 498b8f00080000 4885c9');j('84','nv_bad')
    h('4883791800');j('84','nv_bad')
    h('ba'+d(len(abi.READ)));r('4c8d05','read43')
    h('41b900020000 498d87000a0000 4889442420 ff5118');check('nv_bad')
    h('498db7000a0000');r('488d3d','resp43');h('b910000000 f3a6');j('85','nv_bad')
    h('817e2100010000');j('85','nv_bad')
    h('807e2000');j('85','nv_bad')
    h('31c0 4883c438 c3')
    L('nv_bad');h('b801000000 4883c438 c3')
    L('same_nv');h('4883ec28');call('read_nv');h('4883c428 85c0');j('85','invalid')
    h('498db7100a0000 498dbf000d0000 6a0459 f348a7');j('85','invalid')
    h('31c0 c3')

    L('record')
    h('498db700200000 48b8'+abi.TAG.hex()+'483906');j('85','invalid')
    h('8b4608 3d0f270000');j('87','invalid')
    h('83e001 39d8');j('85','invalid')
    h('817e1000040000');j('82','invalid')
    h('817e10'+d(abi.BANK-512));j('87','invalid')
    h('4883ec28 4889f1 ba'+d(abi.BANK)+'4d8d87200c0000');call('n_sha256')
    h('498db720200000 498dbf000c0000 6a0459 f348a5')
    h('498d8f000c0000 ba40000000 4d8d87400c0000');call('n_sha256')
    h('4883c428 498db7400c0000 498dbf000d0000 6a0459 f348a7');j('85','invalid')
    if pin is not None:
        h('498db7200c0000');r('488d3d','signed_bank');h('6a0459 f348a7');j('85','invalid')
    h('31c0 c3')
    L('invalid');h('b801000000 c3')
    if pin is not None:
        sys.path.append(str(ROOT/'os31o'))
        from secure_chain import emit_gate
        emit_gate(a)
        L('signed_bank');a.raw.extend(pin)
    L('tcg43');a.raw.extend(bytes.fromhex('6c767f605574be42930be4d76db2720f'))
    L('read43');a.raw.extend(abi.READ)
    L('resp43');a.raw.extend(bytes.fromhex('80020000003500000000000000220020'))
    for tag in ('secure','degraded','repair','restored'):
        L(tag+'_msg');a.raw.extend(b'PZ43:'+tag.upper().encode()+b'\r\n\0')
    crypto.emit(a)
    return manager.pack(a,b'PZSAFE43'),a.labels
