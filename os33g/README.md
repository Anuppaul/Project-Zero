# R33-G native SMP

[VM results](../research/R33-G.md) · [Saved architecture](../os31/TARGET-ARCHITECTURE.md) · [v6 app and disk ABI](../os33f/README.md)

The guest executes hand-authored instruction bytes. Python places bytes, resolves relative offsets, prepares signed test media and reads VM observations. The AP reset stub starts in 16-bit mode as required by SIPI. It enables PAE, NX and long mode and jumps directly into the 64-bit resident. No host runtime, compiler or assembler is part of this path.

## Boot and CPU ownership

[Native layout](native.py) extends the existing loader and resident at named boundaries. Before the final UEFI map the guest locates MP Services, checks that all processors are enabled and healthy, checks each xAPIC ID against its index and reserves a low loader page on SMP. The profile accepts 1–8 dense IDs beginning with BSP 0. Other reported topologies fail admission. Firmware does not schedule the resident.

After ExitBootServices the BSP installs a supervisor-only UC/NX LAPIC leaf, uses LINT0 for the PIC/PIT interrupt and writes the SIPI page RW/NX before sealing it RX. INIT and two SIPIs target all other processors. Each AP selects its own bank from the hardware ID, installs GDT, IDT, TSS, RSP0 and IST stacks, seals descriptor pages and acknowledges startup. The BSP clears and unmaps the temporary page and requires a CR3 rendezvous. CPU 0 retains the original resident stack. Each AP has a 64 KiB bank with five unmapped stack guards. The data extent reserves seven banks regardless of the active count.

## Dispatch and memory ordering

[CPU-local scheduler](scheduler_g.py) keeps slots 0 and 1 on CPU 0. Slot i from 2 through 15 belongs to CPU (i − 1) modulo the number online. Each CPU has its own cursor, saved resident state, switch counters and interrupt stack. It scans the bounded ready set for its own slots. Ring 3 runs with private CR3, integer context, IOPL zero and CR0.TS set. The BSP uses the inherited PIT. Each AP arms a one-shot LAPIC timer on user entry and sleeps with STI/HLT when idle. An IPI starts each dispatch or invalidation phase.

1. The BSP publishes a dispatch epoch, wakes APs and runs its own slice. Each CPU takes at most one user slice. Timer interrupts and INT 80h return through the local saved frame.
2. The service path verifies the hardware CPU's scheduler record, running slot, CR3, permissions and generation. A FIFO ticket serializes the shared SDK and allocator changes. Independent CPUs can request heap resize concurrently. The physical allocator and arena continue to use the [R33-F ownership and scrubbing rules](../os33f/frames.py). There is no parallel unsynchronized mutation of shared frame metadata.
3. The manager waits for APs before taking a ticket. All CPUs return to the resident CR3 and acknowledge quiescence before the BSP changes the catalog, retires tasks or reuses slots. Each task has one CPU owner. A heap resize detaches the caller's user root on that CPU. Other CPUs cannot run that root. No global mappings or PCIDs survive the switch.
4. The BSP publishes a second epoch after lifecycle changes. APs reload CR3, read the private PDPT pointers through the published supervisor aliases and compare them to the corresponding arena PTEs. Absent roots must be unmapped. APs reload CR3 again before acknowledgement. The BSP cannot issue the next dispatch until all acknowledgements arrive.

## Reproduction

Use the [existing VM lab](../os33e/README.md) with QEMU TCG, OVMF, swtpm, Python cryptography and the Q35 signing utilities. Use disposable VM media only. Run from the repository root with assertions enabled.

```sh
(cd os33g && sha256sum -c SHA256SUMS)
python os33g/repro.py
for n in 1 2 4 8; do python -u os33g/check.py "$n" || exit 1; done
python -u os33g/stress.py
python -u os33g/authority.py
python -u os33g/q35.py
```

The first two commands check the archive. The later commands launch new VMs. To reconcile a fresh run, redirect each VM command's stdout and stderr in a disposable copy to cpu1.log, cpu2.log, cpu4.log, cpu8.log, stress.log, authority.log and q35.log under os33g, respectively. Rerun repro.py. Elapsed times, interrupt counts, ticket contention and disposable signing certificates can differ. Keep the archived manifest with the archived logs. The stress JSON contains public moduli and signatures only.

For an EFI image use `python os33g/native.py --modulus public-modulus.bin --mode reboot --output BOOTX64.EFI`. Supply the same 256-byte little-endian public modulus used for v6 provisioning. The matching v6 media, pinned manager program and TPM state are required. No new disk format is introduced.
