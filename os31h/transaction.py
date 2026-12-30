"""R31-H two-slot durable transaction/mount engine, literal x86-64 only.

FCTL at report+19c000; ACTIVE/WORK/SCAN private pages follow. Generation
parity selects slot (gen-1)&1. Slot commit sector is invalidated and flushed
before any body writes; body flushed before seal; seal flushed before RAM
publication. A dirty invalid volume is never silently reformatted. R15 is
trusted report. All entries preserve nonvolatile registers.
"""
import struct
F=0x19c000; ACTIVE=0x19d000; WORK=0x19e000; SCAN=0x19f000; BUF=0x196000
STATE=8; GEN=16; SLOT=24; VALID=32; REJECT=40; TX=48; COMMITS=56; ABORTS=64; MODE=72; RESULT=80; FORMATS=88
BODY=2560; COMMIT=2560

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n&0xffffffff).hex()
    def q(n):return struct.pack('<Q',n&0xffffffffffffffff).hex()
    def go(name):j('e9',name)
    def br(cc,name):j('0f'+cc,name)
    def call(name):j('e8',name)
    def check(name):h('4885c0');br('85',name)
    def setf(off,val):h('49c787'+d(F+off)+d(val))
    def cmpf(off,val):h('4983bf'+d(F+off)+f'{val&255:02x}')
    def loadf(off):h('498b87'+d(F+off))
    def storef(off):h('498987'+d(F+off))
    def incf(off):h('49ff87'+d(F+off))
    def setmem(off,val):h('49c787'+d(off)+d(val))
    def loadmem(off):h('498b87'+d(off))
    def storemem(off):h('498987'+d(off))
    def clear(off,length=4096):h('498dbf'+d(off)+' 31c0 b9'+d(length//8)+' fc f348ab')
    def copy(src,dst,n):h('498db7'+d(src)+' 498dbf'+d(dst)+' b9'+d(n//8)+' fc f348a5')
    def memcmp(off,val,label):
        h('48b8'+q(val)+' 493987'+d(off));br('85',label)
    def magic(off,value):h('48b8'+value.hex());storemem(off)
    def status(n):h('48c7c0'+d(n))
    def epilogue():storef(RESULT);h('415d 415c 5b c3')

    L('fs_hash')
    # RSI bytes, RCX count -> RAX FNV-1a 64-bit. Empty returns offset basis.
    h('48b8'+q(0xcbf29ce484222325)+' 49b8'+q(0x100000001b3)+' 4885c9');br('84','fs_hash_done')
    L('fs_hash_loop');h('0fb616 4831d0 490fafc0 48ffc6 48ffc9');br('85','fs_hash_loop')
    L('fs_hash_done');h('c3')

    L('fs_mount')
    h('53 4154 4155')
    cmpf(0,0);br('85','fs_mount_reentry')
    clear(F,4*4096);magic(F,b'PZFS0001')
    h('4531e4') # slot index R12
    L('fs_mount_scan')
    h('4489e1');call('fs_scan_slot')
    h('4885c0');br('88','fs_mount_fault')
    h('4883f800');br('84','fs_mount_next')
    h('4883f801');br('84','fs_mount_valid')
    h('4883f802');br('85','fs_mount_invalid')
    h('4d0fab a7'+d(F+REJECT));go('fs_mount_next') # BTS qword rejected,r12
    L('fs_mount_valid')
    h('4d0fab a7'+d(F+VALID))
    loadmem(SCAN+8);h('493b87'+d(F+GEN));br('86','fs_mount_next')
    storef(GEN);h('4d89a7'+d(F+SLOT));copy(SCAN,ACTIVE,BODY)
    L('fs_mount_next');h('41ffc4 4183fc02');br('82','fs_mount_scan')
    cmpf(GEN,0);br('84','fs_mount_no_valid')
    clear(SCAN);setf(STATE,1);setf(MODE,1);h('31c0');go('fs_mount_done')
    L('fs_mount_no_valid')
    cmpf(REJECT,0);br('85','fs_mount_invalid')
    cmpf(VALID,0);br('85','fs_mount_invalid')
    # Only two completely zero slots reach formatting. Root ID 1 is a
    # directory record, other records/header padding remain all zero.
    clear(WORK);magic(WORK,b'PZFSB001')
    for off,val in ((8,1),(16,1),(24,1),(512,1)):setmem(WORK+off,val)
    setf(STATE,1);setf(TX,1);setf(MODE,2)
    call('fs_commit');check('fs_mount_fault')
    incf(FORMATS);clear(SCAN);h('31c0');go('fs_mount_done')
    L('fs_mount_reentry');status(-22);go('fs_mount_done')
    L('fs_mount_invalid');status(-22)
    L('fs_mount_fault');setf(STATE,2);setf(TX,0)
    L('fs_mount_done');epilogue()

    # Inspect a complete slot without writing it. ECX slot, result 0 empty,
    # 1 valid, 2 nonzero invalid, negative actual block I/O error. Keep the
    # candidate body in SCAN only; the selected ACTIVE copy is separate.
    L('fs_scan_slot');h('53 4154 4155 89cb 4189dc 49c1e404 4983c410')
    clear(SCAN)
    for sector,dest in ((0,COMMIT),(1,0),(2,512),(3,1024),(4,1536),(5,2048)):
        h('4c89e0 4883c0'+f'{sector:02x}');call('blk_read');check('fs_scan_done')
        copy(BUF,SCAN+dest,512)
    h('498dbf'+d(SCAN)+' b980010000 31c0 f348af');br('84','fs_scan_empty')
    memcmp(SCAN+COMMIT,int.from_bytes(b'PZFSC001','little'),'fs_scan_bad')
    h('4d8baf'+d(SCAN+COMMIT+8)+' 4d85ed');br('84','fs_scan_bad')
    h('4c89e8 48f7d0 493987'+d(SCAN+COMMIT+24));br('85','fs_scan_bad')
    loadmem(SCAN+COMMIT+16);h('48f7d0 493987'+d(SCAN+COMMIT+32));br('85','fs_scan_bad')
    h('49399f'+d(SCAN+COMMIT+40));br('85','fs_scan_bad')
    h('498d45ff 83e001 4839d8');br('85','fs_scan_bad')
    h('4983bf'+d(SCAN+COMMIT+48)+'01');br('85','fs_scan_bad')
    h('498db7'+d(SCAN+COMMIT)+' b938000000');call('fs_hash')
    h('493987'+d(SCAN+COMMIT+56));br('85','fs_scan_bad')
    h('498dbf'+d(SCAN+COMMIT+64)+' b938000000 31c0 f348af');br('85','fs_scan_bad')
    h('4d39af'+d(SCAN+8));br('85','fs_scan_bad')
    h('498db7'+d(SCAN)+' b9'+d(BODY));call('fs_hash')
    h('493987'+d(SCAN+COMMIT+16));br('85','fs_scan_bad')
    h('498db7'+d(SCAN));call('fs_validate');check('fs_scan_bad')
    h('b801000000');go('fs_scan_done')
    L('fs_scan_bad');h('b802000000');go('fs_scan_done')
    L('fs_scan_empty');h('31c0')
    L('fs_scan_done');h('415d 415c 5b c3')

    L('fs_begin')
    cmpf(STATE,1);br('85','fs_simple_unmounted')
    cmpf(TX,0);br('85','fs_simple_busy')
    loadf(GEN);h('4885c0');br('84','fs_simple_invalid')
    h('4883f8ff');br('84','fs_simple_invalid')
    copy(ACTIVE,WORK,4096)
    h('49ff87'+d(WORK+8));setf(TX,1);h('31c0');go('fs_simple_done')
    L('fs_abort')
    cmpf(STATE,1);br('85','fs_simple_unmounted')
    cmpf(TX,1);br('85','fs_simple_invalid')
    clear(WORK);setf(TX,0);incf(ABORTS);h('31c0');go('fs_simple_done')
    L('fs_simple_unmounted');status(-19);go('fs_simple_done')
    L('fs_simple_busy');status(-16);go('fs_simple_done')
    L('fs_simple_invalid');status(-22)
    L('fs_simple_done');storef(RESULT);h('c3')

    L('fs_commit')
    h('53 4154 4155')
    cmpf(STATE,1);br('85','fs_commit_unmounted')
    cmpf(TX,1);br('85','fs_commit_invalid')
    cmpf(COMMITS,-1);br('84','fs_commit_invalid')
    loadf(GEN);h('4883f8ff');br('84','fs_commit_invalid')
    h('48ffc0 4889c3 493987'+d(WORK+8));br('85','fs_commit_invalid')
    h('4c8d60ff 4183e401 4d89e5 49c1e504 4983c510')
    cmpf(GEN,0);br('84','fs_commit_validate')
    h('4d39a7'+d(F+SLOT));br('84','fs_commit_invalid')
    L('fs_commit_validate')
    # Validate full canonical body before the first disk mutation, plus the
    # unused private work-page tail to avoid carrying hidden scratch bytes.
    h('498dbf'+d(WORK+BODY)+' b9c0000000 31c0 fc f348af');br('85','fs_commit_invalid')
    h('498db7'+d(WORK));call('fs_validate');check('fs_commit_invalid')
    clear(BUF,512);h('4c89e8');call('blk_write');check('fs_commit_iofail')
    call('blk_flush');check('fs_commit_iofail')
    L('fs_tx_invalidated')
    h('4d0fb3a7'+d(F+VALID)+' 4d0fb3a7'+d(F+REJECT))
    for idx in range(5):
        copy(WORK+512*idx,BUF,512)
        h('4c89e8 4883c0'+f'{idx+1:02x}');call('blk_write');check('fs_commit_iofail')
        if idx==0:L('fs_tx_body_first')
    call('blk_flush');check('fs_commit_iofail')
    L('fs_tx_body_flushed')
    clear(BUF,512);magic(BUF,b'PZFSC001')
    h('49899f'+d(BUF+8))
    h('498db7'+d(WORK)+' b9'+d(BODY));call('fs_hash');storemem(BUF+16)
    h('48f7d0');storemem(BUF+32)
    h('4889d8 48f7d0');storemem(BUF+24)
    h('4d89a7'+d(BUF+40));setmem(BUF+48,1)
    h('498db7'+d(BUF)+' b938000000');call('fs_hash');storemem(BUF+56)
    h('4c89e8');call('blk_write');check('fs_commit_iofail')
    L('fs_tx_commit_written')
    call('blk_flush');check('fs_commit_iofail')
    L('fs_tx_committed')
    # Publish only after final successful flush. The older active body stays
    # intact during all earlier checkpoints and on errors.
    copy(WORK,ACTIVE,BODY)
    h('49899f'+d(F+GEN)+' 4d89a7'+d(F+SLOT))
    h('4d0faba7'+d(F+VALID)+' 4d0fb3a7'+d(F+REJECT))
    setf(TX,0);incf(COMMITS);clear(WORK);h('31c0');go('fs_commit_done')
    L('fs_commit_iofail')
    h('4889c3');setf(STATE,2);setf(TX,0);clear(WORK);h('4889d8');go('fs_commit_done')
    L('fs_commit_unmounted');status(-19);go('fs_commit_done')
    L('fs_commit_invalid');status(-22)
    L('fs_commit_done');epilogue()
