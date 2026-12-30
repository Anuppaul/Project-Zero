"""R31-G bounded ATA PIO service, literal machine code and fixed layout only.

Only the independently admitted legacy secondary master is selected. Never
access primary ports. Single 512-byte transfer at fixed supervisor buffer
R15+0x196000; RAX is unsigned LBA, result RAX signed status. Public entries
preserve nonvolatile registers and IF. Write admission is deliberately only
LBA 8/9 on the exact 4096-sector disposable volume; no generic disk writes.
No retry on uncertain I/O: latch FAULT, reject later operations without I/O.
"""
import struct
C=0x195000; B=0x196000; IDENT=0x197000; E=0x198000
MAGIC=b'PZATA001'
STATE=8; CAP=16; SIZE=24; READS=32; WRITES=40; FLUSH=48; DENIED=56
COMMANDS=64; POLLS=72; STATUS=80; RESULT=88; MASK=96; LBA=104; DETACH=112; DIRTY=120

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n&0xffffffff).hex()
    def q(n):return struct.pack('<Q',n&0xffffffffffffffff).hex()
    def go(name):j('e9',name)
    def br(cc,name):j('0f'+cc,name)
    def call(name):j('e8',name)
    def setc(off,n):h('49c787'+d(C+off)+d(n))
    def cmpc(off,n):h('4983bf'+d(C+off)+f'{n&255:02x}')
    def inc(off):h('49ff87'+d(C+off))
    def mark(bit):h('49818f'+d(C+MASK)+d(1<<bit))
    def load(off):h('498b87'+d(C+off))
    def store(off):h('498987'+d(C+off))
    def port(n):h('66ba'+struct.pack('<H',n).hex())
    def out(n,v):port(n);h('b0'+f'{v:02x}'+' ee')
    def check(name='blk_init_fail'):h('4885c0');br('85',name)
    def compare_result(n,name):h('483d'+d(n));br('85',name)
    def copy_evidence(i):
        h('498db7'+d(B)+' 498dbf'+d(E+i*512)+' b940000000 fc f348a5')
    def pattern_check(start,stride,fail):
        h('b0'+f'{start:02x}'+' 41b8'+d(stride));call('blk_pattern_check');check(fail)
    def read_init(lba):
        h('b8'+d(lba)+' 4531d2');call('blk_transfer');check()

    L('blk_init')
    h('9c fa fc')
    cmpc(0,0);br('85','blk_init_reentry')
    h('498dbf'+d(C)+' 31c0 b900080000 f348ab')
    h('48b8'+MAGIC.hex());store(0);setc(STATE,1)
    # Gate all port I/O on the uniquely admitted PCI compatibility record.
    h('498db7'+d(0x192000)+' 48b8'+b'PZDEV001'.hex()+' 483906');br('85','blk_no_device')
    h('48837e1001');br('85','blk_no_device')
    h('48837e2000');br('85','blk_no_device')
    h('488b4618 4885c0');br('84','blk_no_device')
    h('4889c2 48c1ea20 4885d2');br('85','blk_no_device')
    h('a900000080');br('84','blk_no_device')
    h('a903000000');br('85','blk_no_device')
    h('8b4630 3d86801070');br('84','blk_ident_admitted')
    h('3d86801171');br('85','blk_no_device')
    L('blk_ident_admitted')
    h('8b4638 250004ffff 3d00000101');br('85','blk_no_device')
    h('f6464001');br('84','blk_no_device')
    h('f7465000000080');br('84','blk_no_device')
    # Secondary device control nIEN=1; master selected, 400 ns settle.
    out(0x376,2);out(0x176,0xa0);call('ata_delay')
    h('4531c0');call('ata_wait');check()
    for reg in (0x172,0x173,0x174,0x175):out(reg,0)
    inc(COMMANDS);out(0x177,0xec);call('ata_delay')
    h('41b808000000');call('ata_wait');check()
    h('498dbf'+d(IDENT)+' b900010000');port(0x170);h('fc f3666d')
    call('ata_delay');h('4531c0');call('ata_wait');check()
    call('ata_final_status');check()
    # Identify: ATA not packet, LBA28 present, exactly 4096 logical sectors,
    # 512-byte logical words (ATA default if word106 validity absent), FLUSH.
    h('498db7'+d(IDENT)+' 66f7060080');br('85','blk_bad_fixture')
    h('66f746620002');br('84','blk_bad_fixture')
    h('817e78'+d(4096));br('85','blk_bad_fixture')
    h('0fb786d4000000 2500c00000 3d00400000');br('85','blk_sector_default')
    h('66f786d40000000010');br('85','blk_bad_fixture')
    L('blk_sector_default')
    h('66f786a60000000010');br('84','blk_bad_fixture')
    setc(CAP,4096);setc(SIZE,512);mark(0)
    read_init(0)
    h('498db7'+d(B))
    for off,val in enumerate((int.from_bytes(b'PZBLK001','little'),4096,512,0x31415441445a50)):
        h('48b8'+q(val)+(' 483906' if off==0 else ' 483946'+f'{off*8:02x}'));br('85','blk_bad_fixture')
    h('488d7e20 b93c000000 31c0 f348af');br('85','blk_bad_fixture')
    copy_evidence(0);mark(1)
    for slot,lba,start,stride in ((1,1,3,17),(2,4095,7,29)):
        read_init(lba);pattern_check(start,stride,'blk_bad_fixture');copy_evidence(slot);mark(slot+1)
    for slot,lba,start,stride in ((3,8,0x51,13),(4,9,0xa7,19)):
        read_init(lba)
        h('498dbf'+d(B)+' b940000000 31c0 f348af');br('84',f'blk_initial_ok_{lba}')
        pattern_check(start,stride,'blk_bad_fixture')
        L(f'blk_initial_ok_{lba}');copy_evidence(slot);mark(slot+1)
    setc(STATE,2);h('31c0');go('blk_finish')
    L('blk_no_device');h('48c7c0edffffff');go('blk_init_fail')
    L('blk_bad_fixture');h('48c7c0eaffffff');go('blk_init_fail')
    L('blk_init_fail');setc(STATE,4);go('blk_finish')
    L('blk_init_reentry');h('48c7c0eaffffff');go('blk_denial')

    # Public I/O operations: all admission checks precede any port access.
    L('blk_read');h('9c fa fc')
    cmpc(STATE,2);br('85','blk_closed')
    h('483d00100000');br('83','blk_invalid')
    h('4531d2');call('blk_transfer');go('blk_io_result')
    L('blk_write');h('9c fa fc')
    cmpc(STATE,2);br('85','blk_closed')
    h('4883f808');br('84','blk_write_ok')
    h('4883f809');br('85','blk_invalid')
    L('blk_write_ok');h('41ba01000000');call('blk_transfer');go('blk_io_result')
    L('blk_flush');h('9c fa fc')
    cmpc(STATE,2);br('85','blk_closed')
    call('ata_flush');go('blk_io_result')
    L('blk_close');h('9c fa fc')
    cmpc(STATE,2);br('85','blk_closed')
    cmpc(DIRTY,0);br('84','blk_close_idle')
    call('ata_flush');check('blk_io_result')
    L('blk_close_idle')
    h('4531c0');call('ata_wait');check('blk_io_result')
    call('ata_final_status');check('blk_io_result')
    h('498dbf'+d(B)+' 31c0 b900020000 f348ab')
    setc(STATE,3);inc(DETACH);go('blk_finish')
    L('blk_io_result');h('4885c0');br('84','blk_finish')
    setc(STATE,4);go('blk_finish')
    L('blk_closed');h('48c7c0edffffff');go('blk_denial')
    L('blk_invalid');h('48c7c0eaffffff')
    L('blk_denial');inc(DENIED)
    L('blk_finish');store(RESULT);h('9d c3')

    # Trusted internal transfer: RAX LBA, R10D 0/1 read/write; only called
    # after public policy or during the read-only volume identification.
    L('blk_transfer')
    h('4989c1');store(LBA)
    h('4883ec08 4531c0');call('ata_wait');check('blk_transfer_exit')
    out(0x176,0xe0);call('ata_delay')
    h('4531c0');call('ata_wait');check('blk_transfer_exit')
    out(0x172,1)
    port(0x173);h('4489c8 ee 48c1e808')
    port(0x174);h('ee 48c1e808')
    port(0x175);h('ee')
    inc(COMMANDS);port(0x177);h('b020 4585d2');br('84','blk_issue_rw')
    h('b030')
    L('blk_issue_rw');h('ee');call('ata_delay')
    h('41b808000000');call('ata_wait');check('blk_transfer_exit')
    port(0x170);h('b900010000 4585d2');br('85','blk_data_out')
    h('498dbf'+d(B)+' f3666d');go('blk_rw_complete')
    L('blk_data_out');h('498db7'+d(B)+' f3666f')
    L('blk_rw_complete');call('ata_delay')
    h('4531c0');call('ata_wait');check('blk_transfer_exit')
    call('ata_final_status');check('blk_transfer_exit')
    h('4585d2');br('85','blk_write_count')
    inc(READS);go('blk_transfer_exit')
    L('blk_write_count');inc(WRITES);setc(DIRTY,1)
    L('blk_transfer_exit');h('4883c408 c3')
    L('ata_flush')
    h('4883ec08 4531c0');call('ata_wait');check('ata_flush_exit')
    inc(COMMANDS);out(0x177,0xe7);call('ata_delay')
    h('4531c0');call('ata_wait');check('ata_flush_exit')
    call('ata_final_status');check('ata_flush_exit')
    inc(FLUSH);setc(DIRTY,0)
    L('ata_flush_exit');h('4883c408 c3')

    L('ata_delay')
    # Four alternate-status reads provide the legacy selection/command
    # settling interval. No regular-status IRQ acknowledgment during delay.
    port(0x376);h('ec ec ec ec 0fb6c0')
    h('498387'+d(C+POLLS)+'04');store(STATUS);h('c3')
    L('ata_wait')
    # R8B expected DRQ (0 or 8). 1,048,576 reads max per wait. BSY is
    # evaluated first; ERR/DF only once BSY clear. Reject absent bus.
    h('b900001000');port(0x376)
    L('ata_wait_loop');h('ec 0fb6c0');inc(POLLS);store(STATUS)
    h('84c0');br('84','ata_absent')
    h('3cff');br('84','ata_absent')
    h('a880');br('85','ata_wait_next')
    h('a821');br('85','ata_error')
    h('a840');br('84','ata_wait_next')
    h('2408 4438c0');br('84','ata_wait_ok')
    L('ata_wait_next');h('ffc9');br('85','ata_wait_loop')
    h('48c7c092ffffff c3')
    L('ata_absent');h('48c7c0edffffff c3')
    L('ata_error');h('48c7c0fbffffff c3')
    L('ata_wait_ok');h('31c0 c3')
    L('ata_final_status')
    port(0x177);h('ec 0fb6c0');inc(POLLS);store(STATUS)
    h('a8a9');br('85','ata_error')
    h('a840');br('84','ata_error')
    h('31c0 c3')

    L('blk_pattern_check')
    h('498db7'+d(B)+' b900020000')
    L('blk_pattern_cmp_loop');h('3806');br('85','blk_pattern_bad')
    h('4400c0 48ffc6 ffc9');br('85','blk_pattern_cmp_loop')
    h('31c0 c3')
    L('blk_pattern_bad');h('48c7c0eaffffff c3')
    L('blk_pattern_fill')
    h('498dbf'+d(B)+' b900020000 fc')
    L('blk_pattern_fill_loop');h('aa 4400c0 ffc9');br('85','blk_pattern_fill_loop')
    h('c3')

    L('blk_probe')
    # R12 stores the pre-denial native command count; preserve caller's R12.
    h('4154');call('blk_init');check('blk_probe_exit')
    for lba,start,stride,slot in ((8,0x51,13,5),(9,0xa7,19,6)):
        h('b0'+f'{start:02x}'+' 41b8'+d(stride));call('blk_pattern_fill')
        h('b8'+d(lba));call('blk_write');check('blk_probe_exit')
        h('b8'+d(lba));call('blk_read');check('blk_probe_exit')
        pattern_check(start,stride,'blk_probe_exit');copy_evidence(slot);mark(slot+1)
    call('blk_flush');check('blk_probe_exit');mark(8)
    h('4d8ba7'+d(C+COMMANDS))
    for label,lba in (('blk_read',4096),('blk_read',-1),('blk_write',0),('blk_write',7)):
        h('48b8'+q(lba));call(label);compare_result(-22,'blk_probe_bad')
    h('4d39a7'+d(C+COMMANDS));br('85','blk_probe_bad');mark(9)
    call('blk_close');check('blk_probe_exit');mark(10)
    for label,lba in (('blk_read',8),('blk_write',8),('blk_flush',0),('blk_close',0)):
        h('b8'+d(lba));call(label);compare_result(-19,'blk_probe_bad')
    h('4d39a7'+d(C+COMMANDS));br('85','blk_probe_bad');mark(11)
    for field,val in ((STATE,3),(READS,7),(WRITES,2),(FLUSH,1),(DENIED,8),
                      (COMMANDS,11),(RESULT,-19),(LBA,9),(DETACH,1),(DIRTY,0)):
        cmpc(field,val);br('85','blk_probe_bad')
    h('4981bf'+d(C+MASK)+d(0xfff));br('85','blk_probe_bad')
    h('31c0');go('blk_probe_exit')
    L('blk_probe_bad');h('48c7c0eaffffff')
    L('blk_probe_exit');h('415c c3')
