# R31-E — isolated native task execution

**OS-05 profile:** single-CPU x86-64 UEFI/OVMF, QEMU TCG, legacy PIC/PIT, fixed ten-task integer-only cohort. Literal x86-64 runtime code, with Python only for byte placement, explicit relocations, PE and boot disk packaging, independent test/verification tooling. No compiler, assembler, Git CLI, Linux kernel or interpreter in resident execution.

## Boot and replay

Use isolated disposable VMs (no host disk passthrough). Decompress the boot image, copy fresh writable OVMF VARS, and boot (adjust distribution paths):

```sh
gzip -dk project-zero-r31e.img.gz
cp /usr/share/OVMF/OVMF_VARS_4M.fd vars.fd
qemu-system-x86_64 -machine q35,accel=tcg -cpu qemu64,+nx -m 256 \
  -nodefaults -display none -nic none -no-reboot -serial stdio \
  -drive if=pflash,format=raw,unit=0,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive if=pflash,format=raw,unit=1,file=vars.fd \
  -drive if=none,format=raw,id=esp,snapshot=on,file=project-zero-r31e.img \
  -device virtio-blk-pci,drive=esp,bootindex=1
```

From repository root run `sh os31e/verify.sh`. It includes all R31-A/B/C/D regression suites, deterministic EFI/disk rebuild, native task root construction and PE refusal checks, actual multi-VM execution, full physical page-table and CPU exception/interrupt trace oracles, live privilege checkpoints and negative VM fault tests. Set `QEMU`, `OVMF_CODE`, `OVMF_VARS`, optionally `QEMU_DATA` to installed paths. Test tools use private FIFO channels and hardware breakpoints only for disposable VMs. From this directory `sha256sum -c SHA256SUMS` checks committed files.

## Native execution contract

The trusted scheduler owns records and page tables. Existing R31-C/D runtime and immutable binary artifacts are retained, with optional emitter extensions; predecessor images rebuild byte-identically. Data extent now 0x18c000. GDT user data selector 0x2b, user code selector 0x33 (ring 0 remains 0x08/0x10; TSS selector 0x18). Sole DPL3 gate IDT vector 0x80, interrupt gate; all other vectors DPL0. TSS.RSP0 receives IRQ0 and software INT80 privilege entries; IST1 handles user faults, IST2 double faults, IST3 NMI. Every root shares the same supervisor low mappings including privileged text, TSS, IDT, stacks and records.

| Offset from report | Region |
|---|---|
| 0x14a000 | PZSCH001 scheduler control page |
| 0x14b000 + 0x100 × task | Fixed task record (10 records) |
| 0x150000 + 0x6000 × task | Task private physical block |
| block + 0x0000 / 0x1000 / 0x2000 / 0x3000 | PML4 / user PDPT / PD / PT |
| block + 0x4000 / 0x5000 | Private RW/NX data / stack |

Each root copies only the supervisor PML4[0]; PML4[1] points to its private user tables. User virtual addresses identical for every task but physical backing distinct:

| User VA | Permission |
|---|---|
| 0x8000000000 | One immutable RX code page |
| 0x8000001000 | One private RW/NX data page |
| 0x8000002000 | Unmapped lower guard |
| 0x8000003000 | One private RW/NX stack page |
| 0x8000004000 | Unmapped upper guard; initial stack top |

No other user leaf present. Code pages dedicated and physically distinct; supervisor identity aliases are never user accessible. User data qword0 holds known report address specifically as a denied-read test operand, qword1 task ID, rest zero initially. The builder prevalidates root/base/code pages transactionally before writing any task region.

`task_run` saves kernel continuation and callee-saved state, sets CR0.TS and zeroes FS/GS bases (FSGSBASE disabled), initializes ten contexts, and dispatches with CR3 switch and IRETQ. All task GPRs start zero, RFLAGS 0x202 (IOPL0). After PIT IRQ0 accounting/EOI, user-origin interrupt saves all 15 non-RSP GPRs plus RIP/CS/RFLAGS/RSP/SS; kernel-origin IRQ returns immediately. Ready tasks are selected in bounded cyclic index order, excluding retired tasks. One quantum per delivered IRQ0. Native INT80 scalar ABI: RAX=1 yield (returns 0), RAX=2 finish (does not return); unknown op returns signed -38 with round-robin reschedule. No caller-supplied pointer dereference.

User exceptions capture exact vector/error/RIP and PF CR2, retire just that task; invalid resumable contexts also retire. NMI independent of scheduler, double fault and unarmed CPL0 exception remain terminal. When all tasks reach a terminal state, restore kernel CR3, CR0, segment selectors, saved FS/GS bases, continuation, callee-saved GPRs and flags. Native readiness gate additionally admits only the expected two completions, eight verified faults, yields/denials and real worker preemptions.

### Scheduler diagnostics

PZSCH001 control page: magic, then qwords at +0x08 active, +0x10 current index (all ones inactive), +0x18 dispatches, +0x20 preemptions, +0x28 syscalls, +0x30 completions, +0x38 faults, +0x40 saved kernel RSP, +0x48 saved kernel flags, +0x50 denials, +0x58 first dispatches, +0x60 yields, +0x68 saved CR0, +0x70 saved CR3, +0x78/+0x80 saved FS/GS bases.

Each record: qword +0 state (1 ready, 2 running, 3 completed, 4 fault), +8 CR3, +0x10 dispatches, +0x18 preemptions, +0x20 syscalls, +0x28 yields, +0x30 vector, +0x38 error, +0x40 fault RIP, +0x48 PF CR2 (zero for other faults). +0x50..0xc7 GPR array RAX,RBX,RCX,RDX,RSI,RDI,RBP,R8,R9,R10,R11,R12,R13,R14,R15. +0xc8..0xef hardware frame RIP,CS,RFLAGS,RSP,SS. Remaining bytes zero.

## Evidence and boundaries

Two workers independently execute 12,000,000 affine iterations each, verify all integer registers and stack canaries, test unknown syscall and yield, then finish. Worker data is independently compared byte-exact, including resulting digests `b493cdbcce30ceef`, `1aa9f5b2ddd8aa0f`. Eight other user programs actually trigger: supervisor read (#PF5), stack overflow into guard (#PF6), write to RX code (#PF7), NX fetch (#PF21), CLI (#GP0), UD2 (#UD0), blocked PXOR (#NM0), port IN (#GP0). Actual CPU trace and captured task frames agree, all task code/data/stack pages separately verified. An extra test changes only the address register of task2 in a disposable VM to attempt reading task1's known physical identity page; the CPU denies access, all tasks retire, target data remains exact, and the native expected-result gate refuses that altered witness. An unarmed kernel fault remains fail-stop.

Fixed cohort; no arbitrary executable loader, dynamic process creation/reclamation, SMP, persistent concurrent device services, IPC or authenticated external subject grants, FPU/SIMD task contexts, side-channel guarantees, physical hardware or production security certification. User FPU/SIMD is deliberately refused, not shared. The initial timer profile remains R31-D legacy PIC/PIT; the clock and preemption account actual delivered IRQs, not lost time. The same kernel stack is reused at each privilege entry on a single CPU, with interrupts cleared while scheduling and dedicated NMI/DF stacks. User stack is one mapped page with two guards. Task initialization/allocation is reserved fixed-size memory, not a general process allocator. These are deliberate bounded foundation choices for OS-05; later gates add service/IPC/application lifecycle. See [research](../research/R31-E.md), [complete evidence](verification.log), [OS ledger](../os31/ARCHITECTURE.md).
