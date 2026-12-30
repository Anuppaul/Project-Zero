# R31-C · Physical frames and protected virtual memory

[Gate ledger](../os31/ARCHITECTURE.md) · [Research and evidence](../research/R31-C.md) · [Full verification](verification.log)

This milestone extends R31-B with an independent, four-level x86-64 address space. Runtime instructions are literal machine-code bytes. Python arranges bytes and PE sections, applies relative offsets, packages a disk image and verifies external behavior.

## Reproduce

Use the [isolated QEMU/OVMF environment](../os31b/README.md) with fresh copies of firmware variables. Do not write this experimental image to a physical disk. The scripts use workspace or system-installed VM binaries via the same environment variables as R31-B. No network, host installation, compiler or assembler is needed for the replay.

```sh
(cd os31c && sha256sum -c SHA256SUMS)
sh os31c/verify.sh
```

The suite includes R31-A/B regressions, a byte-exact rebuild, independent media recovery, host instruction execution with separate test oracles, and real guest CPU execution in QEMU TCG. The debugger is used for an independent peak-state checkpoint and a separate terminal test that deliberately reattempts a disarmed page fault by changing two VM registers. Neither test changes the release image. The serial-only run accesses neither debugger, debug port nor guest memory.

## Memory ABI

Physical frames are 4 KiB aligned, in [1 MiB, 4 GiB). One byte per frame covers all 1,048,576 possible low-4-GiB frames. Only non-runtime EfiConventionalMemory (type 7) from the version-1 map becomes free. Unlisted holes, low memory, other EFI types (runtime, ACPI, loader, MMIO and Boot Services), type-7 descriptors with the runtime attribute, and the complete PE image extent remain reserved. Higher frames are outside this profile. No firmware reclaim or runtime service call is performed.

State values are 0 reserved, 1 free, 2 allocated/unmapped and 3 mapped. Internal SysV AMD64 functions operate on an exclusively owned mapped state and mapped inputs. The allocator uses deterministic first-fit; state is unchanged on malformed initialization, unusable free or exhaustion.

| phys.bin (1,101 bytes) | Arguments and result |
|---|---|
| offset 0 — init | state, map, map bytes, stride, aligned image start, exclusive image end in RDI/RSI/RDX/RCX/R8/R9. Returns 0 or -22. |
| offset 389 — alloc | state in RDI. Returns aligned physical address or 0 for exhaustion/invalid extent. |
| offset 458 — free | state in RDI, address in RSI. Returns 0 or -22. Only state 2 is freed. |

The native builder maps the header R/NX, code RX, constants R/NX, data RW/NX and IDT R/NX. Two stack guard pages and the relocation section are absent. Other RAM and MMIO have no identity mapping. The resident uses its own PML4/PDPT/PD/PT, GDT and minimal IDT. CR4.PGE is cleared, CR3 replaced, EFER.NXE and CR0.WP enabled. LA57/PCID and CPU without NX are refused during bootstrap. Only 4 KiB supervisor pages are mapped. No mapped leaf is writable and executable.

A managed arena of 512 virtual pages starts at 0x100000000. The separate `arena.bin` operates on state and one 4 KiB leaf PT. Common arguments use RDI (state), RSI (PT) and RDX (slot index).

| arena.bin (499 bytes) | RCX | Action |
|---|---|---|
| offset 0 — map | physical address | Map allocated/unmapped frame in empty slot, RW/NX. |
| offset 11 — protect | mode 0=RO/NX, 1=RW/NX, 2=RX | Change permissions of existing mapping, preserve hardware A/D. |
| offset 22 — unmap | 0 | Remove mapping and restore state 2. |

All return 0 or -22. Refusals do not mutate state or PTE. The managed PT must be exclusive to this arena and the state from the matching allocator. Mapping rejects duplicate physical frames and checks bounds. Guest-only wrappers issue targeted INVLPG on every successful operation and clear the entire page on map. To execute new code, write bytes into an RW/NX page, then protect it RX. No identity alias of an arena frame exists. Mapped frames cannot be freed. Bytes may remain in unmapped physical memory but are cleared before exposure again.

These are trusted serialized control-plane operations. Low-level routines assume valid mapped state/input spans, no concurrent page-table mutations, and a caller enforcing ownership. They are not unprivileged system calls.

## Layout of retained PE data

Offsets from the writable data section start:

| Offset | Object |
|---|---|
| 0..255 | Existing R31-B boot record and memory summary |
| 0x100..0x100ff | Final memory map |
| 0x11000 | Queue/work records |
| 0x12000 | Nonpresent lower stack guard |
| 0x13000..0x21fff | 60 KiB downward-growing private stack |
| 0x22000 | Nonpresent upper stack guard |
| 0x23000..0x122fff | Physical frame state table (1 MiB) |
| 0x123000 | PML4 |
| 0x124000 | PDPT |
| 0x125000..0x128fff | Four low-4-GiB PDs |
| 0x129000..0x12cfff | Four-page identity PT pool |
| 0x12d000 and 0x12e000 | Arena PD and PT |
| 0x12f000 | IDT |
| 0x130000 | GDT, GDTR, IDTR and diagnostics |
| 0x130100 | PZMEM003 diagnostic record |
| 0x130200 | Fault records (CR2, error, RIP as three u64s each) |

PZMEM003 starts with eight-byte magic, followed by fifteen u64s in order: private CR3, frame A, frame B, expected and observed controlled fault counts, expected CR2, expected error, expected RIP, armed continuation (cleared on recovery), completed phase, checked individual arena calls, returned frame C, identity PT pages used, arena fill and drain counts.

Startup tests write and execute a tiny native callable through permission changes, test allocation/release denial, clear remapped frames, fill 512 slots, protect 510 interior slots RO/NX, check their data, drain and release those slots, and resume the R31-B event loop. The final two arena frames remain RX and RW/NX respectively. Twelve expected CPL0 fault probes check CR2/error/RIP before resuming through the limited IDT handler. Unexpected faults and other vectors fail stop. General exception recovery, nested faults, TSS/IST and interrupt services belong to OS-04.

## Scope

One boot address space, one CPU, low-4-GiB frames, fixed 2 MiB mapping arena. Code/constants are protected and W+X and aliases prevented under this trusted mutation contract. Mutable allocator and page-table metadata are RW/NX supervisor pages. Untrusted application isolation, address-space switching, SMP/TLB shootdown, high RAM, larger arenas, huge pages, DMA/IOMMU and physical-machine/Secure Boot qualification are outside the current VM gate. Guard pages were tested with accesses, not actual stack overflow. No production or hardware security certification is claimed.
