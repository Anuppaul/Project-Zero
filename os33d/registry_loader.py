"""R33-D literal x86-64 selected-slot registry admission and reclamation.
Derived from R31-K with a supervisor-only selection mask; survivors stay mapped.

Only external byte placement occurs in Python. The native loader runs on the
trusted single CPU, with interrupts masked, in the resident address space.
Only pinned boot identities and the signed policy-authorized deferred package are accepted. PZFS is read-only here.
"""
import struct
from registry_abi import C,J,SIZE,pool,extra,WORK

SELECT=J+16
APPCTRL=0x373000
APPREC=0x374000
SLOTS=0x375000
STRIDE=0x7000
COUNT=4
DATA=0x4000
STACK=0x5000
CODE=0x6000
REQ=0x1a0000
OUT=REQ+256
PML4=0x123000
PDPT=0x124000
PD=0x125000
PT=0x129000
PT_END=0x12d000
MAGIC=b'PZLOAD01'
ADMIT=8;COUNT_ADMIT=16;MISSING=24;REJECTED=32;CLEAN=40;CLEAN_MASK=48;FSERR=56
SLOT_REC=64
STATUS=0;RIGHTS=8;LENGTH=16;FILEID=24
MASK64=2**64-1

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n&0xffffffff).hex()
    def q(n):return struct.pack('<Q',n&MASK64).hex()
    def cjmp(cc,label):j('0f'+cc,label)
    def go(label):j('e9',label)
    def call(label):j('e8',label)
    def err():h('48c7c0eaffffff')
    def incc(off):h('49ff87'+d(C+off))
    def setrec(off,n):h('49c745'+f'{off:02x}'+d(n))
    def lea(reg,off):
        code={'rdi':'498dbf','rsi':'498db7','r12':'4d8da7','r13':'4d8daf','rcx':'498d8f','rdx':'498d97','rax':'498d87'}
        h(code[reg]+d(off))
    def prologue(local=False):
        # Eight bytes at entry, six pushes, then padding -> call-aligned.
        h('9c fa 53 55 4154 4155 4156 fc')
        h('4881ec'+d(0x128 if local else 8))
    def epilogue(local=False):
        h('4881c4'+d(0x128 if local else 8)+'415e415d415c5d5b9dc3')
    def require_kernel(label):
        # Existing identity layout must be in 32-bit physical address range;
        # interrupts are disabled and CR3 is the private kernel root.
        h('6641f7c7ff0f');cjmp('85',label)
        h('b8'+d((1<<32)-SIZE)+'4939c7');cjmp('87',label)
        h('0f20d8');lea('rdx',PML4);h('4839d0');cjmp('85',label)
        h('0f20c0 a900000100');cjmp('84',label) # supervisor WP
        h('0f20e0 a900000200');cjmp('85',label) # PCID off; no stale task TLBs
        h('b9800000c0 0f32 a900080000');cjmp('84',label) # EFER.NXE
        h('4983bf'+d(APPCTRL+8)+'00');cjmp('85',label)
    def get_pte(i,bad,readonly=False,addr=None):
        lea('rdi',SLOTS+i*STRIDE+CODE if addr is None else addr)
        call('loader_identity_pte')
        h('4885c0');cjmp('84',bad)
        h('4989c6') # R14 pointer, RDI preserved by helper
        h('48ba'+q(0x8000000000000001 if readonly else 0x8000000000000003)+'4809fa')
        h('498b0e 4883e19f 4839d1');cjmp('85',bad)

    L('loader_init');prologue(local=True)
    require_kernel('loader_init_bad')
    # On initial boot require pristine global metadata. On a re-admission
    # independently validate only the selected empty slot, never touch survivors.
    h('4983bf'+d(C)+'00');cjmp('85','loader_reentry')
    h('4983bf'+d(SELECT)+'03');cjmp('85','loader_init_bad')
    lea('rdi',C);h('31c0 b900020000 f348af');cjmp('85','loader_init_bad')
    go('loader_check_slots')
    L('loader_reentry')
    h('48b8'+MAGIC.hex()+'493987'+d(C));cjmp('85','loader_init_bad')
    h('498b87'+d(SELECT)+'4883f801');cjmp('84','loader_reentry_mask')
    h('4883f802');cjmp('84','loader_reentry_mask')
    h('4883f804');cjmp('84','loader_reentry_mask')
    h('4883f808');cjmp('85','loader_init_bad')
    L('loader_reentry_mask')
    h('498587'+d(C+ADMIT));cjmp('85','loader_init_bad')
    L('loader_check_slots')
    for i in range(COUNT):
        skip='loader_initial_skip_'+str(i)
        h('41f787'+d(SELECT)+d(1<<i));cjmp('84',skip)
        lea('rdi',C+SLOT_REC+i*32);h('31c0 b904000000 f348af');cjmp('85','loader_init_bad')
        lea('rdi',SLOTS+i*STRIDE);h('31c0 b9'+d(STRIDE//8)+'f348af');cjmp('85','loader_init_bad')
        get_pte(i,'loader_init_bad')
        if i>=2:
            lea('rdi',extra(i));h('31c0 b900060000 f348af');cjmp('85','loader_init_bad')
            for n in range(3):get_pte(i,'loader_init_bad',addr=extra(i)+4096*n)
        L(skip)
    # Preserve the caller's filesystem request name and readback buffer.
    h('4889e7');lea('rsi',REQ);h('b904000000 f348a5')
    lea('rsi',OUT);h('b920000000 f348a5')
    h('48b8'+MAGIC.hex()+'498987'+d(C))
    for i in range(COUNT):
        prefix='loader_slot_'+str(i)
        end=prefix+'_done'
        malformed=prefix+'_rejected'
        missing=prefix+'_missing'
        fserr=prefix+'_fserr'
        h('41f787'+d(SELECT)+d(1<<i));cjmp('84',end)
        lea('r12',SLOTS+i*STRIDE)
        lea('r13',C+SLOT_REC+i*32)
        if i>=2:
            # Registry admission returns the already authenticated resident
            # body pointer; no user address or PZFS runtime file is accepted.
            h('498b87'+d(pool(i)));call('reg_admit')
            h('4885c0');cjmp('84',missing)
            h('4889c5 8b4510 49894508 8b4514 49894510 8b450c 49894518')
        else:
            h('48b8'+f'app{i}.pza'.encode().hex()+'498987'+d(REQ))
            h('bb01000000 b908000000');call('fs_lookup')
            h('4883f8fe');cjmp('84',missing)
            h('4883f802');cjmp('8c',fserr)
            h('4883f808');cjmp('87',fserr)
            h('49894518 4889c5')
            call('fs_read')
            h('4883f8eb');cjmp('84',malformed)
            h('4885c0');cjmp('88',fserr)
            h('483dc0000000');cjmp('85',malformed)
            lea('rsi',OUT)
            h('48b8'+b'PZAPP001'.hex()+'483906');cjmp('85',malformed)
            h('837e0801');cjmp('85',malformed)
            h('837e0c'+f'{i:02x}');cjmp('85',malformed)
            h('f74610f8ffffff');cjmp('85',malformed)
            h('8b4614 83f801');cjmp('82',malformed)
            h('3da0000000');cjmp('87',malformed)
            h('48837e1800');cjmp('85',malformed)
            j('488d3d','app_package_'+str(i))
            h('b918000000 f348a7');cjmp('85',malformed)
            lea('rsi',OUT);h('8b4610 49894508 8b4614 49894510')
        get_pte(i,'loader_init_internal')
        # All code bytes are initialized under kernel RW/NX, before there is
        # any task root, PT or user alias. Trap-fill the remainder of the page.
        h('498dbc24'+d(CODE)+'48b8cccccccccccccccc b900020000 f348ab')
        h('498dbc24'+d(CODE))
        if i>=2:
            h('8b4520 498987'+d(pool(i)+120))
            lea('rsi',WORK+256);h('b900020000 f348a5')
            lea('rdi',extra(i));h('b900060000 f348a5')
            # Unused RX bytes trap, while uninitialized RW bytes remain zero.
            h('498b4510 483d00100000');cjmp('83',prefix+'_tail')
            h('498dbc0400600000 b900100000 29c1 b0cc f3aa')
            h('31c0');go(prefix+'_second')
            L(prefix+'_tail');h('2d00100000')
            L(prefix+'_second');h('498dbc07'+d(extra(i))+'b900100000 29c1 b0cc f3aa')
            lea('rdi',SLOTS+i*STRIDE+CODE)
        else:
            lea('rsi',OUT+32);h('498b4d10 f3a4')
        # Clear write permission and invalidate the existing supervisor leaf.
        # The remaining leaf is R/NX, never a writable alias of user RX.
        h('498326fd 498dbc24'+d(CODE)+'0f013f')
        if i>=2:
            for n in range(2):
                get_pte(i,'loader_init_internal',addr=extra(i)+4096*n);h('498326fd 0f013f')
        L('loader_before_publish_'+str(i))
        # Private root page is zero at this point. Build every non-root
        # private level and user leaf before installing PML4[1].
        for target,off in ((0x2000,0x1000),(0x3000,0x2000)):
            h('498d8424'+d(target)+'4883c807 49898424'+d(off))
        h('498d8424'+d(CODE)+'4883c805 49898424'+d(0x3000 if i<2 else 0x3020))
        if i>=2:
            for n,flags in enumerate((5,(1<<63)|5,(1<<63)|7)):
                lea('rax',extra(i)+4096*n);h('48ba'+q(flags)+'4809d0 49898424'+d(0x3028+n*8))
        h('48ba0700000000000080')
        for target,off in ((DATA,0x3008),(STACK,0x3018)):
            h('498d8424'+d(target)+'4809d0 49898424'+d(off))
        h('498b87'+d(PML4)+'49890424')
        h('498d8424'+d(0x1000)+'4883c807 4989442408')
        setrec(STATUS,1)
        h('49838f'+d(C+ADMIT)+f'{1<<i:02x}');incc(COUNT_ADMIT)
        L('loader_after_publish_'+str(i));go(end)
        L(missing);setrec(STATUS,2);incc(MISSING);go(end)
        L(malformed);setrec(STATUS,3);incc(REJECTED);go(end)
        L(fserr);setrec(STATUS,4);incc(FSERR)
        L(end)
    h('31c0');go('loader_init_restore')
    L('loader_init_internal');err()
    L('loader_init_restore')
    # Restore the filesystem scratch even for abnormal internal rejection.
    h('4989c4 4889e6');lea('rdi',REQ);h('b904000000 f348a5')
    lea('rdi',OUT);h('b920000000 f348a5 4c89e0')
    go('loader_init_done')
    L('loader_init_bad');err()
    L('loader_init_done');epilogue(local=True)

    L('loader_cleanup');prologue()
    require_kernel('loader_cleanup_bad')
    h('48b8'+MAGIC.hex()+'493987'+d(C));cjmp('85','loader_cleanup_bad')
    # One cleanup per admitted batch. Empty batch is harmless, also returns
    # an exact zero count/mask. Reject a partially cleaned batch on reentry.
    h('4983bf'+d(C+CLEAN)+'00');cjmp('85','loader_cleanup_bad')
    h('4983bf'+d(C+CLEAN_MASK)+'00');cjmp('85','loader_cleanup_bad')
    h('498b87'+d(C+ADMIT)+'4883f80f');cjmp('87','loader_cleanup_bad')
    # Validate mask/count before any mutation; the 4-bit popcount needs no
    # additional CPU feature and cannot overflow.
    h('4889c1 83e101 4889c2 48d1ea 83e201 01d1 4889c2 48c1ea02 83e201 01d1 48c1e803 83e001 01c1 493b8f'+d(C+COUNT_ADMIT));cjmp('85','loader_cleanup_bad')
    # Requested cleanup is exactly one currently admitted slot.
    h('498b87'+d(SELECT)+'4883f801');cjmp('84','loader_cleanup_mask')
    h('4883f802');cjmp('84','loader_cleanup_mask')
    h('4883f804');cjmp('84','loader_cleanup_mask')
    h('4883f808');cjmp('85','loader_cleanup_bad')
    L('loader_cleanup_mask')
    h('498587'+d(C+ADMIT));cjmp('84','loader_cleanup_bad')
    # Validate every selected root and terminal record before any mutation.
    # All private code aliases must still be RO/NX.
    for i in range(COUNT):
        skip='loader_cleanup_validate_skip_'+str(i)
        h('41f787'+d(SELECT)+d(1<<i));cjmp('84',skip)
        lea('r13',C+SLOT_REC+i*32)
        h('49837d0001');cjmp('85','loader_cleanup_bad')
        h('498b87'+d(APPREC+i*0x100)+'4883f803');cjmp('84',skip+'_terminal')
        h('4883f804');cjmp('85','loader_cleanup_bad')
        L(skip+'_terminal')
        get_pte(i,'loader_cleanup_bad',readonly=True)
        lea('r12',SLOTS+i*STRIDE)
        # The exact user code leaf, in particular, may never acquire W.
        h('498d9424'+d(CODE)+'4883ca05 498b8424'+d(0x3000 if i<2 else 0x3020)+'4883e09f 4839d0');cjmp('85','loader_cleanup_bad')
        # Verify actual root identity and all user hierarchy pointers, with
        # hardware accessed bits allowed. No large or alternate-page alias.
        h('498b87'+d(PML4)+'4883e0df 498b1424 4883e2df 4839c2');cjmp('85','loader_cleanup_bad')
        for target,off in ((0x1000,8),(0x2000,0x1000),(0x3000,0x2000)):
            h('498d9424'+d(target)+'4883ca07 498b8424'+d(off)+'4883e0df 4839d0');cjmp('85','loader_cleanup_bad')
        h('49b80700000000000080')
        for target,off in ((DATA,0x3008),(STACK,0x3018)):
            h('498d9424'+d(target)+'4c09c2 498b8424'+d(off)+'4883e09f 4839d0');cjmp('85','loader_cleanup_bad')
        # All unused entries must be zero, so no additional alias survives.
        if i>=2:
            for n,flags in enumerate((5,(1<<63)|5,(1<<63)|7)):
                get_pte(i,'loader_cleanup_bad',n<2,extra(i)+4096*n)
                lea('rdx',extra(i)+4096*n);h('48b8'+q(flags)+'4809c2 498b8424'+d(0x3028+n*8)+'4883e09f 4839d0');cjmp('85','loader_cleanup_bad')
        unused=((0x3020,508),) if i<2 else ((0x3000,1),(0x3040,504))
        for start,n in ((16,510),(0x1008,511),(0x2008,511),(0x3010,1))+unused:
            h('498dbc24'+d(start)+'31c0 b9'+d(n)+'f348af');cjmp('85','loader_cleanup_bad')
        L(skip)
    # Revoke all selected user roots first, before any code page is made
    # writable again. CR3 is kernel, PCID is off, all task PTEs nonglobal.
    for i in range(COUNT):
        skip='loader_cleanup_revoke_skip_'+str(i)
        h('41f787'+d(SELECT)+d(1<<i));cjmp('84',skip)
        h('49c787'+d(SLOTS+i*STRIDE+8)+'00000000') # clear root[1]
        h('49c787'+d(SLOTS+i*STRIDE+0x3000)+'00000000') # clear code leaf
        L(skip)
    L('loader_cleanup_revoked')
    h('0f20d8 0f22d8')
    for i in range(COUNT):
        skip='loader_cleanup_scrub_skip_'+str(i)
        h('41f787'+d(SELECT)+d(1<<i));cjmp('84',skip)
        get_pte(i,'loader_cleanup_bad',readonly=True)
        # User aliases are absent before RW/NX is restored at the only
        # supervisor alias. Flush then zero all seven pages, including PTs.
        L('loader_cleanup_before_unseal_'+str(i))
        h('49830e02 0f013f')
        lea('rdi',SLOTS+i*STRIDE)
        h('31c0 b9'+d(STRIDE//8)+'f348ab')
        h('49838f'+d(C+CLEAN_MASK)+f'{1<<i:02x}');incc(CLEAN)
        if i>=2:
            for n in range(2):
                get_pte(i,'loader_cleanup_bad',True,extra(i)+4096*n);h('49830e02 0f013f')
            lea('rdi',extra(i));h('31c0 b900060000 f348ab')
        L('loader_cleanup_after_scrub_'+str(i))
        L(skip)
    h('31c0');go('loader_cleanup_done')
    L('loader_cleanup_bad');err()
    L('loader_cleanup_done');epilogue()

    # Native identity walk using the already established four low PDs and
    # ordinary identity PT pool, never the independent VGA MMIO PT.
    # Input RDI page address (retained); output RAX=PTE address or zero.
    L('loader_identity_pte')
    h('498b87'+d(PML4)+'4883e0df');lea('rcx',PDPT);h('4883c903 4839c8');cjmp('85','loader_pte_bad')
    # Find actual PDPT slot, require it points to its assigned low PD page.
    h('4889f8 48c1e81e');lea('rcx',PDPT);h('488b14c1 48c1e00c');lea('rcx',PD)
    h('4801c1 4889c8 4883c803 4883e2df 4839c2');cjmp('85','loader_pte_bad')
    # Find PDE and verify ordinary present supervisor table, without flags
    # except A. Then check pool bounds and compute PTE index.
    h('4889f8 48c1e815 25ff010000 488b04c1 4889c2 482500f0ffff 4883e2df 4889c1 4883c903 4839ca');cjmp('85','loader_pte_bad')
    lea('rcx',PT);h('4839c8');cjmp('82','loader_pte_bad')
    lea('rcx',PT_END);h('4839c8');cjmp('83','loader_pte_bad')
    h('4889f9 48c1e90c 81e1ff010000 488d04c8 c3')
    L('loader_pte_bad');h('31c0 c3')
