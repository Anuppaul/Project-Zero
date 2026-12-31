# R34 CPU placement and register state

[VM evidence](../research/R34.md) · [Target architecture](../os31/TARGET-ARCHITECTURE.md) · [SMP startup and barriers](../os33g/README.md) · [Application ABI](../os33f/README.md)

[Resident bytes](runtime.py) extend the R33-G loader and scheduler. The OS executes literal instruction bytes with relative fixups. Python prepares images, signed workload files and external checks. The resident executes all scheduling, context switches, heap operations and retirement decisions on the guest CPUs.

## Ownership at a scheduling boundary

1. Each CPU runs at most one local slice per dispatch epoch. Services 0 and 1 remain on the boot CPU. A manager action waits for other CPUs to return to the resident address space before obtaining the shared service ticket.
2. After the join and lifecycle changes, CPU 0 compares the live mask with its last published mask. A stable mask preserves ownership. Otherwise it scans active slots in ascending order. Each application goes to the CPU with the fewest assignments so far, including the pinned services. The lowest hardware ID wins ties. A slot keeps its register bank and page-table root when its owner changes.
3. A single manager operation per slice separates close from readmission. Retiring a slot zeros its 512-byte register bank, visit mask and save/restore counts. Admission starts from zeros with x87 control word 0x037f and MXCSR 0x1f80. The cumulative transfer counts survive slot reuse.
4. Before the next dispatch, peers reload CR3, check the live roots against the supervisor arena, flush again and acknowledge the observation epoch. The inherited allocator serializes shared frame changes under a FIFO ticket. Only one CPU may run a given private root at a time.

## Register handling

Every CPU checks for x87, FXSR, SSE and SSE2. The dispatcher verifies the selected CPU against the slot owner, clears TS and uses FXRSTOR64 before returning to user mode. The common timer, syscall and fault path uses FXSAVE64, restores the neutral image, then sets TS until the resident restores its saved control state. Integer registers continue to travel in the existing task record. OSXSAVE, FSGSBASE and PCID remain disabled.

| Offset from resident report | Supervisor-only data |
| --- | --- |
| 0x415000 | 16 aligned 512-byte banks |
| 0x417000 | Neutral register image |
| 0x418000 | Mask, placement passes, transfers and retirements as four 64-bit counters or fields |
| 0x418020 | Eight byte-sized CPU loads |
| 0x418080, 0x418100, 0x418180, 0x418200 | Per-slot moves, visited CPU masks, saves and restores, 16 qwords each |

The placement policy counts tasks. It does not sample utilization. Removing a low slot may shift many owners. The test with a hole at slot 4 measures that cost explicitly.

## Reproduce

Use the [existing disposable VM lab](../os33e/README.md) with QEMU TCG, OVMF, swtpm, Python cryptography and the [Q35 tools](../os31o/). Run at the repository root with assertions enabled. The first two commands verify the archive and rebuild the unsigned profiles. The remaining commands boot fresh VMs.

```sh
(cd os34 && sha256sum -c SHA256SUMS)
python os34/repro.py
for n in 1 2 4 8; do python -u os34/verify.py "$n" || exit 1; done
for n in 2 4; do python -u os34/migration.py "$n" || exit 1; done
python -u os34/authority.py
python -u os34/watchdog.py
python -u os34/q35.py
```

To reconcile new observations in a disposable checkout, redirect each boot command's stdout and stderr to the corresponding cpuN.log, moveN.log, authority.log, watchdog.log or q35.log in os34. Run repro.py again. The manifest covers the original archive. Timing, interrupt counts, queue contention and temporary signing certificates can vary.

For an unsigned PC EFI image, use `python os34/runtime.py --modulus ROOT.bin --mode reboot --output BOOTX64.EFI` with an existing 256-byte little-endian public modulus, a fresh output path and matching v6 test media. The migration fixture contains public moduli and signatures. Each guest workload is reconstructed and verified before use. The Q35 run creates its own disposable firmware enrollment and signing material.
