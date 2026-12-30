# Project Zero OS — record-native architecture through R31-D

## Goal and selection

An independent operating system whose resident code, ABI adapters, drivers and applications are authored as literal x86-64 instruction bytes. External tooling may lay out binary records/sections, apply explicit relocations and verify/test artifacts. No compiler, assembler, language VM or Linux kernel is part of the delivered OS design. UEFI firmware is an initial platform service, not an OS runtime.

Use existing hardware interfaces, not the structure of a proprietary or existing OS clone. The owner selected an original record-native model: explicit resource authority and event/work scheduling instead of beginning from a POSIX process/file-descriptor ABI or a desktop compatibility layer. These are design choices, not a claim of unprecedented mechanisms.

## Execution and ownership model

1. **Firmware aperture**: UEFI x64 EFI application obtains an exact bounded memory snapshot. The versioned PZBOOT01 handoff feeds native record admission. R31-A returns to firmware. [R31-B](../os31b/) passes the final map key to ExitBootServices and starts a private-stack polling loop.
2. **Resource fabric**: PZAUTH01 immutable generation-tagged authority snapshots encode subject/resource/operation rights. In a future isolation phase, a trusted publisher alone selects the current generation, authenticates subject identity from protected execution context and maps grants read-only. Caller-supplied identifiers are not authentication.
3. **Event plane**: PZOSQ001 bounded records describe ready ticks, priority, identity and FIFO insertion sequence. PZ resource #1 denotes the first queue; its signal permission (bit 3) gates native enqueue through the dispatcher. Today the scheduler selects records, not CPU contexts. Resident executors will have hardware-bound event sources and private stacks; per-core queues, budgets and starvation tests are future gates.
4. **Memory fabric**: PZMEM001 summarizes validated nonoverlapping firmware physical ranges. R31-C initializes a deterministic physical frame allocator from non-runtime conventional pages below 4 GiB, excluding low memory and the complete image. The resident installs private four-level page tables and a 512-slot arena whose map/protect/unmap transitions enforce NX/W^X and ownership in a serialized, supervisor-only profile. Other RAM is unmapped. Wider physical and virtual capacity, untrusted isolation and SMP are future work.
5. **Interrupt plane**: R31-D owns GDT/IDT/TSS, 256 interrupt gates and four guarded 16 KiB stack regions. Exceptions run on IST1, double faults on IST2, NMI on IST3; unexpected faults fail stop. The bootstrap CPU receives legacy PIC/PIT IRQs and accounts delivered ticks as a monotonic rational clock. APIC, SMP and user privilege transitions are deferred.
6. **Boundary and compartments**: In a resident build a small privileged control plane owns the page tables, interrupt vectors, scheduler state and authority snapshots. Device services and applications execute in separately mapped compartments. Cross-compartment work is an authenticated record transaction with explicit bounded handles, not arbitrary pointers. Hardware privilege transitions, copy/validation, revocation and fault containment must be qualified before claiming security.
7. **SDK bridge**: Port reusable DBES routines whose contracts are genuinely freestanding, one by one. Linux/Xlib/GLib/syscall-based SDK apps are not OS-native merely because their instruction bytes are native. New display, block, filesystem, input, network and user runtime services must implement their own hardware and record contracts.

## OS acceptance ledger

The twelve original gates track verified functionality. R31-A covers the host preboot foundation. [R31-B](../research/R31-B.md) adds an actual UEFI VM transition and ongoing serial work. [R31-C](../research/R31-C.md) adds private paging, frame allocation and a protected virtual arena. [R31-D](../research/R31-D.md) installs sealed descriptor tables, TSS/IST stacks, exception recovery and native legacy PIC/PIT interrupt delivery with a monotonic tick clock.

| Gate | Required acceptance | R31-D status |
|---|---|---|
| OS-01 | Native preboot record foundation; repeatable EFI/GPT media, actual host CPU execution and refusal oracles | PASS (bounded host lab) |
| OS-02 | Actual UEFI VM boot, live map and firmware handoff, ExitBootServices transition, resident entry | [PASS in QEMU/OVMF](../os31b/verification.log) |
| OS-03 | Native protected physical memory allocator and virtual mapping, NX/W^X, reservations | [PASS in bounded QEMU/OVMF profile](../os31c/verification.log) |
| OS-04 | IDT/GDT/TSS, exception recovery, interrupt controller, monotonic timer | [PASS in bounded single-core PIC/PIT QEMU profile](../os31d/verification.log) |
| OS-05 | Independent task context, guarded stacks, isolation, scheduling and fault containment | OPEN |
| OS-06 | Trusted authority publication, revocation, IPC and authenticated compartment gates | OPEN |
| OS-07 | Device discovery, bounded block and console/input driver lifecycle | OPEN |
| OS-08 | Persistent native filesystem, transactional crash recovery | OPEN |
| OS-09 | Network device and native networking service, isolation and error paths | OPEN |
| OS-10 | Native display, window, text and input stack using compatible SDK pieces | OPEN |
| OS-11 | Native application ABI, executable admission, SDK tools/services and consuming apps | OPEN |
| OS-12 | Reproducible full OS release, boot/install/update/rollback, VM and hardware regression/security qualification | OPEN |

**4/12 OS gates passed.** Gate count (33.3%) does not measure engineering effort. Historical OS 5% was a research estimate and is superseded by the explicit gate ledger.

## Technical reference boundaries

UEFI Forum Specification, Boot Services GetMemoryMap/ExitBootServices: https://uefi.org/sites/default/files/resources/UEFI_Spec_2_8_final.pdf (firmware map key is only current for that snapshot, successful ExitBootServices changes ownership permanently). ACPI specification 6.4 memory map interface: https://uefi.org/htmlspecs/ACPI_Spec_6_4_html/15_System_Address_Map_Interfaces/uefi-getmemorymap-boot-services-function.html . Intel system programming manual: https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developers-manual.pdf (hardware paging, descriptor tables, interrupt and privilege architecture). Adopt only the required hardware interfaces; record formats, execution contract and admission policy are our design, not a copied OS architecture.
