"""R33-G CPU-local ring-3 round-robin scheduler, one dispatch per resident slice.
Literal R31-F context machinery retained with independent state and bounded budgets.
All executable bytes are manually authored. Per-CPU cursors and timer preemption.
"""
import struct
from registry_abi import C,J,SIZE

CONTROL=0x373000
RECORDS=0x374000
COUNT=16
STRIDE=0x100
TASK_CR3=0x375000
TASK_STEP=0x7000
KERNEL_CR3=0x123000
RSP0=0x13a000
USER_ENTRY=0x8000000000
USER_STACK=USER_ENTRY+0x4000
MAGIC=b'PZAPSC01'
LOADER=C
BUDGET_IRQ=32
LAST=J+0x08
BUDGET_CALL=128 # historical reference only; no lifetime call ceiling
# control qwords
ACTIVE=0x08;CURRENT=0x10;SWITCHES=0x18;PREEMPTIONS=0x20
SYSCALLS=0x28;COMPLETIONS=0x30;FAULTS=0x38;KERNEL_RSP=0x40
KERNEL_FLAGS=0x48;DENIALS=0x50;INITIAL=0x58;YIELDS=0x60
SAVED_CR0=0x68;SAVED_CR3=0x70;SAVED_FS=0x78;SAVED_GS=0x80
ADMITTED=0x88;TARGET=0x90;TIMEOUTS=0x98
# record: state0 empty,1 ready,2 running,3 completed,4 fault
# software-timeout terminal uses VECTOR=0x100 (not a CPU exception vector)
STATE=0;CR3=8;SWITCH_IN=0x10;PREEMPT=0x18;CALLS=0x20;YIELD=0x28
VECTOR=0x30;ERROR=0x38;FAULT_RIP=0x40;FAULT_CR2=0x48
GPRS=0x50;FRAME=0xc8
RIP=FRAME;CS=0xd0;RFLAGS=0xd8;RSP=0xe0;SS=0xe8
REGS=('rax','rbx','rcx','rdx','rsi','rdi','rbp','r8','r9','r10','r11','r12','r13','r14','r15')

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x).hex()
    def q(x):return struct.pack('<Q',x).hex()
    def bad(cc='85'):j('0f'+cc,'app_task_bad')
    def cmpc(off,val):h('4883bb'+d(off)+f'{val&255:02x}')
    def setc(off,val):h('48c783'+d(off)+d(val&0xffffffff))
    def cmpr(off,val):h('4983be'+d(off)+f'{val&255:02x}')
    def setr(off,val):h('49c786'+d(off)+d(val&0xffffffff))
    def inc_c(off):h('488383'+d(off)+'01');bad('82')
    def inc_r(off):h('498386'+d(off)+'01');bad('82')
    def report():
        j('4c8d3d','report')
        j('e8','mp_control_ptr');h('4889c3')
    # RAX task index -> R14 record. RDX scratch, RAX intact.
    def record():
        h('4889c2 48c1e208 4d8db7'+d(RECORDS)+' 4901d6')
    def save():
        h('4157 4156 4155 4154 4153 4152 4151 4150 55 57 56 52 51 53 50')
    def check_magic():
        h('48ba'+MAGIC.hex()+' 483913');bad()
        cmpc(ACTIVE,1);bad()
    # RAX=CR3 expected task physical root from indexed fixed layout.
    def expected_cr3():
        j('e8','frame_root')
    def canonical(off):
        h('498b86'+d(off)+' 4889c2 48c1e010 48c1f810 4839d0')
        j('0f85','app_task_invalid_context')

    L('app_task_run')
    h('9c fa 53 55 4154 4155 4156 4157 fc')
    report()
    cmpc(0,0);bad()
    h('0f20d8 498d9700301200 4839d0');bad()
    h('0f20e0 a900000100');bad() # CR4.FSGSBASE bit16 clear
    # Verify cohort admission receipt before touching app context storage.
    h('4983bf'+d(0x14a008)+'00');bad() # legacy cohort inactive
    h('4d8d97'+d(LOADER)+' 48b8'+b'PZLOAD01'.hex()+' 493902');bad()
    h('4d8b6208 4981fcffff0000');bad('87') # exactly sixteen possible admission bits
    h('4c89e0 31c9 '+'d1e8 83d100 '*16+'493b4a10');bad()
    h('4989cd') # R13=count, R12=mask
    # Exactly two pages exclusive to app scheduler. Legacy state and loader
    # pages are neither read-write aliases nor cleared here.
    h('4889df 31c0 b900040000 f348ab')
    h('48b8'+MAGIC.hex()+' 488903 4c89a3'+d(ADMITTED)+' 4c89ab'+d(TARGET))
    h('4889a3'+d(KERNEL_RSP)+' 488b442430 488983'+d(KERNEL_FLAGS))
    h('0f20d8 488983'+d(SAVED_CR3)+' 0f20c0 488983'+d(SAVED_CR0))
    h('4883c808 0f22c0') # CR0.TS prevents exposing x87/SIMD
    for msr,off in ((0xc0000100,SAVED_FS),(0xc0000101,SAVED_GS)):
        h('b9'+d(msr)+' 0f32 8983'+d(off)+' 8993'+d(off+4)+' 31c0 31d2 0f30')
    h('498dbf'+d(RECORDS)+' 498d97'+d(TASK_CR3))
    h('48b8'+q(USER_ENTRY)+' 49b8'+q(USER_STACK)+' b9'+d(COUNT))
    L('app_task_init_loop')
    h('41f7c401000000');j('0f84','app_task_init_next')
    h('48c70701000000 48895708 488987'+d(RIP)+' 4c8987'+d(RSP))
    for field,value in ((CS,0x33),(RFLAGS,0x202),(SS,0x2b)):
        h('48c787'+d(field)+d(value))
    L('app_task_init_next')
    h('49d1ec 4881c700010000 4881c2'+d(TASK_STEP)+' ffc9')
    j('0f85','app_task_init_loop')
    setc(ACTIVE,1);setc(CURRENT,COUNT-1)
    j('e9','app_task_choose')

    # Each post-ready dispatch preserves kernel context anew.
    L('app_slice');h('9c fa 53 55 4154 4155 4156 4157 fc')
    report()
    h('48ba'+MAGIC.hex()+'483913');bad()
    cmpc(ACTIVE,0);bad()
    h('0f20d8 498d9700301200 4839d0');bad()
    h('4889a3'+d(KERNEL_RSP)+' 488b442430 488983'+d(KERNEL_FLAGS))
    h('0f20d8 488983'+d(SAVED_CR3)+' 0f20c0 488983'+d(SAVED_CR0))
    h('4883c808 0f22c0')
    for msr,off in ((0xc0000100,SAVED_FS),(0xc0000101,SAVED_GS)):
        h('b9'+d(msr)+' 0f32 8983'+d(off)+' 8993'+d(off+4)+' 31c0 31d2 0f30')
    h('488b83a0000000 488983'+d(CURRENT));setc(ACTIVE,1)
    j('e9','app_slice_choose')

    # PIT handler already accounted and sent EOI; kernel resumes immediately.
    L('app_task_irq0')
    h('f644240803');j('0f84','app_task_kernel_iret')
    save();h('41bd00000000');j('e9','app_task_save')
    L('app_task_kernel_iret');h('48cf')
    L('app_task_syscall')
    save();h('41bd01000000');j('e9','app_task_save')
    L('app_task_fault')
    save();h('41bd02000000');j('e9','app_task_save')
    L('app_task_save')
    h('fc')
    report();check_magic()
    h('f049ff8f'+d(SIZE+184));bad('88')
    h('488b83'+d(CURRENT)+' 4883f8'+f'{COUNT:02x}');bad('83')
    record();cmpr(STATE,2);bad()
    expected_cr3()
    h('493b86'+d(CR3));bad()
    h('0f20da 4839d0');bad()
    h('4889e6 498dbe'+d(GPRS)+' b90f000000 f348a5')
    h('4183fd02');j('0f85','app_task_frame_copy')
    h('488b06 498986'+d(VECTOR)+' 488b4608 498986'+d(ERROR)+' 4883c610')
    L('app_task_frame_copy')
    h('b905000000 f348a5')
    cmpr(CS,0x33);bad()
    cmpr(SS,0x2b);bad()
    h('49f786'+d(RFLAGS)+'02000000');bad('84')
    h('4183fd02');j('0f84','app_task_real_fault')
    canonical(RIP);canonical(RSP)
    h('49f786'+d(RFLAGS)+d(0x27000));j('0f85','app_task_invalid_context')
    h('4183fd00');j('0f84','app_task_preempt')
    inc_c(SYSCALLS);inc_r(CALLS)
    setr(0xf0,0) # cooperative syscall breaks consecutive timer watchdog
    cmpr(GPRS,1);j('0f84','app_task_yield')
    cmpr(GPRS,2);j('0f84','app_task_complete')
    # SDK services are a closed unsigned range. Dispatcher runs with IF
    # clear and trusted R15/RBX/R14, accessing the saved record and private
    # app data only. Unknown opcodes never reach the SDK.
    cmpr(GPRS,0x20);j('0f82','app_task_unknown')
    cmpr(GPRS,0x2f);j('0f87','app_task_unknown')
    h('53 4156 4157 4883ec08')
    j('e8','mp_dispatch')
    h('4883c408 415f 415e 5b')
    j('e9','app_task_ready')
    L('app_task_unknown')
    inc_c(DENIALS);setr(GPRS,-38);j('e9','app_task_ready')
    L('app_task_yield')
    inc_c(YIELDS);inc_r(YIELD);setr(GPRS,0);j('e9','app_task_ready')
    L('app_task_complete')
    inc_c(COMPLETIONS);setr(STATE,3);j('e9','app_task_choose')
    L('app_task_preempt')
    inc_c(PREEMPTIONS);inc_r(PREEMPT)
    inc_r(0xf0);cmpr(0xf0,BUDGET_IRQ);j('0f83','app_task_timeout')
    L('app_task_ready')
    setr(STATE,1);j('e9','app_task_choose')
    L('app_task_timeout')
    # Budget termination is explicitly a software reason, never fabricated as
    # a hardware fault. The interrupted frame and all GPRs remain recorded.
    inc_c(TIMEOUTS)
    setr(VECTOR,0x100);setr(ERROR,0);setr(FAULT_CR2,0)
    j('e9','app_task_mark_fault')
    L('app_task_invalid_context')
    h('4183fd01');j('0f84','app_task_invalid_syscall')
    inc_c(PREEMPTIONS);inc_r(PREEMPT);j('e9','app_task_invalid_mark')
    L('app_task_invalid_syscall');inc_c(SYSCALLS);inc_r(CALLS)
    L('app_task_invalid_mark')
    setr(VECTOR,13);setr(ERROR,0);setr(FAULT_CR2,0)
    j('e9','app_task_mark_fault')
    L('app_task_real_fault')
    setr(FAULT_CR2,0)
    cmpr(VECTOR,14);j('0f85','app_task_mark_fault')
    h('0f20d0 498986'+d(FAULT_CR2))
    L('app_task_mark_fault')
    h('498b86'+d(RIP)+' 498986'+d(FAULT_RIP))
    inc_c(FAULTS);setr(STATE,4)
    # Bounded round-robin. Count self-dispatch when only one READY.
    L('app_task_choose')
    h('488b83'+d(CURRENT)+'488983a0000000');j('e9','app_task_return')
    L('app_slice_choose')
    h('488b83'+d(CURRENT)+' 4883f8'+f'{COUNT:02x}');bad('83')
    # Live upper bound may shrink past the last dispatched index.
    h('418b8f'+d(J+40)+'83f902');bad('82')
    h('83f910');bad('87')
    L('app_task_scan')
    h('ffc0 413b87'+d(J+40));j('0f82','app_task_scan_index')
    h('31c0')
    L('app_task_scan_index')
    h('410fb69407'+d(SIZE+160)+'3b93a8000000');j('0f85','mp_not_mine')
    record();cmpr(STATE,1);j('0f84','app_task_dispatch')
    L('mp_not_mine');h('ffc9');j('0f85','app_task_scan')
    j('e9','app_task_return') # no runnable slot, idle in resident

    L('app_task_dispatch')
    h('488983'+d(CURRENT))
    h('480fab83d8000000')
    cmpr(SWITCH_IN,0);j('0f85','app_task_not_initial')
    inc_c(INITIAL)
    L('app_task_not_initial')
    inc_c(SWITCHES);inc_r(SWITCH_IN);setr(STATE,2)
    expected_cr3()
    h('493b86'+d(CR3));bad()
    # Concurrent dispatch high water, including the short IRET/ISR paths.
    h('50 ba01000000 f0490fc197'+d(SIZE+184)+'48ffc2')
    h('498b87'+d(SIZE+192))
    L('mp_peak_retry');h('4839d0');j('0f83','mp_peak_done')
    h('f0490fb197'+d(SIZE+192));j('0f85','mp_peak_retry')
    L('mp_peak_done');h('58')
    # Switch CR3, policy DS/ES and null FS/GS, then IRET from RSP0.
    h('0f22d8 66b82b00 8ed8 8ec0 31c0 8ee0 8ee8')
    h('4883bba800000000');j('0f84','mp_bsp_stack')
    h('488ba3b0000000 b80000e0fe c7802003000041000000 c78080030000'+d(250000))
    j('e9','mp_user_stack')
    L('mp_bsp_stack');h('498da7'+d(RSP0))
    L('mp_user_stack')
    for field in (SS,RSP,RFLAGS,CS,RIP):h('41ffb6'+d(field))
    # MOV reg,[r14+disp32], restore R14 last.
    for index,reg in ((0,0),(1,3),(2,1),(3,2),(4,6),(5,7),(6,5),
                      (7,8),(8,9),(9,10),(10,11),(11,12),(12,13),(14,15),(13,14)):
        rex=0x4d if reg>=8 else 0x49
        modrm=0x86|((reg&7)<<3)
        h(f'{rex:02x}8b{modrm:02x}'+d(GPRS+index*8))
    h('48cf')

    L('app_task_return')
    setc(ACTIVE,0);setc(CURRENT,-1)
    h('488b83'+d(SAVED_CR3)+' 0f22d8 488b83'+d(SAVED_CR0)+' 0f22c0')
    h('66b81000 8ed8 8ec0 8ed0 31c0 8ee0 8ee8')
    for msr,off in ((0xc0000100,SAVED_FS),(0xc0000101,SAVED_GS)):
        h('b9'+d(msr)+' 8b83'+d(off)+' 8b93'+d(off+4)+' 0f30')
    h('488ba3'+d(KERNEL_RSP)+' 415f 415e 415d 415c 5d 5b b800000000 9d c3')
    L('app_task_bad')
    j('4c8d3d','report')
    j('e9','panic')
