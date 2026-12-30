"""R31-E literal x86-64 machine-code construction of 10 isolated user roots.

R15 is the trusted, page-aligned report base (private identity-mapped image).
Each task owns 0x6000 bytes at report+0x150000+id*0x6000. Four zeroed
paging pages, one data page, one stack page. PML4[0] retains the supervisor
kernel mapping; [1] is a task-private user mapping; all other entries zero.
The user virtual region begins at 0x8000000000: code RX at +0, data RW/NX
at +0x1000, lower guard at +0x2000, stack RW/NX at +0x3000, upper guard
at +0x4000. All leaves except these three are absent. This private one-time
initializer neither switches CR3 nor modifies the kernel's page tables.
"""
import struct

TASK_COUNT=10
TASK_REGION=0x150000
TASK_STRIDE=0x6000
TASK_END=TASK_REGION+TASK_COUNT*TASK_STRIDE
USER_BASE=0x8000000000
USER_STACK_TOP=USER_BASE+0x4000
KERNEL_PML4=0x123000
KERNEL_PDPT=0x124000


def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n).hex()
    def reject(cc):j('0f'+cc,'task_spaces_bad')
    L('task_spaces_init')
    # Reject invalid layout before writing to any destination. The report
    # range must be contained below 4 GiB, matching the kernel identity map.
    h('6641f7c7ff0f');reject('85')
    h('b8'+d((1<<32)-TASK_END)+' 4939c7');reject('87')
    # PML4 slot 0 is the existing supervisor RW path; hardware may have
    # set its accessed bit. Preserve the actual original qword verbatim.
    h('4d8b8f'+d(KERNEL_PML4)+' 4c89c8 4883e0df')
    h('498d8f'+d(KERNEL_PDPT)+' 4883c903 4839c8');reject('85')
    # PE text pages must be individually page-aligned and below data.
    # Contiguous physical code pages are not assumed, but aliases rejected.
    for i in range(TASK_COUNT):
        j('488d05',f'user_code_{i}')
        h('66a9ff0f');reject('85')
        h('4c39f8');reject('83')
        for k in range(i):
            j('488d0d',f'user_code_{k}')
            h('4839c8');reject('84')
    # SysV call alignment. The private helper keeps R9 (kernel PML4[0])
    # and R15 invariant; all caller-visible callee-saved registers survive.
    h('4883ec08 fc')
    for i in range(TASK_COUNT):
        h('4d8d87'+d(TASK_REGION+i*TASK_STRIDE))
        j('488d35',f'user_code_{i}')
        h('ba'+d(i));j('e8','task_space_build_one')
    h('31c0 4883c408 c3')
    L('task_spaces_bad');h('48c7c0eaffffff c3')

    # R8 = block physical base; R9 = copied kernel root entry; RSI = user
    # code physical page; EDX = task ID. Six pages reset including data/stack.
    L('task_space_build_one')
    h('4c89c7 31c0 b9000c0000 f348ab')
    h('4d8908')
    # PML4[1] -> private PDPT[0] -> private PD[0] -> private PT[0].
    for target,offset in ((0x1000,8),(0x2000,0x1000),(0x3000,0x2000)):
        h('498d80'+d(target)+' 4883c807 498980'+d(offset))
    # Code is user-readable/executable, never user-writable.
    h('4889f0 4883c805 49898000300000')
    # User data and stack leaves writable, non-executable; guards absent.
    h('49ba0700000000000080')
    for target,offset in ((0x4000,0x3008),(0x5000,0x3018)):
        h('498d80'+d(target)+' 4c09d0 498980'+d(offset))
    h('4d89b800400000 49899008400000 c3')
