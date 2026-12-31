# R33-F dynamic application memory

[Research and VM results](../research/R33-F.md) · [Saved OS architecture](../os31/TARGET-ARCHITECTURE.md) · [R33-E](../os33e/README.md)

The resident uses literal x86-64 instructions. Python places byte sequences and relative references, signs disposable fixtures, constructs media and verifies observations. All execution, permission checks, frame allocation and recovery decisions run in the guest. No compiler or assembler is used.

## Frame ownership

Slots 0 and 1 retain pinned worker and manager roots. Slots 2–15 have small supervisor records and a reserved virtual range. Their physical pages come from the R31-C physical allocator after catalog, policy, package digest and signature verification. A slot number no longer implies a physical CR3. The scheduler and SDK dispatcher independently resolve the current root from the supervisor arena and check it against the task record. The dispatcher checks hardware CR3 before service access.

For slot i, the supervisor uses virtual address 4 GiB + i × 128 KiB. The following indices are relative to that base. The mapper rejects occupied or aliased frames. The loader completes the lower levels before publishing the task root. All supervisor aliases are NX.

| Supervisor page | Contents | User mapping relative to 0x8000000000 |
| --- | --- | --- |
| 0–3 | PML4, PDPT, PD, PT | None |
| 4, 5 | Private SDK data, stack | 0x1000 and 0x3000, RW/NX |
| 6, 7 | Constants, initialized data and zero tail | 0x14000 RO/NX, 0x15000 RW/NX |
| 8–23 | One to sixteen demand-sized code pages | From 0x4000, RX |
| 24–30 | Zero to seven private heap pages | From 0x18000, RW/NX |
| 31 | Outside this lease | None |

Arena entries 0 and 511 keep their original R31-C mappings. Runtime physical use per active slot is eight fixed pages plus rounded RX pages and current heap pages. The normal ceiling is 434 runtime frames. Inactive slots hold no runtime frames. The scheduler grows its scan bound to the highest occupied or decision-pending slot plus one, then shrinks after release. A surviving task keeps its own root and generation.

## Native interfaces

The [registry operations](../os33e/README.md) retain their operation numbers. Management authority now occupies object 16. Runtime objects 2–15 include the private heap right 0x800. Boot services cannot use this right.

INT 80h with RAX 0x2f resizes the current app's heap. Supply the desired total page count in RBX, the caller's slot in RCX and the current capability generation in RDX. The base stays at 0x8000018000. Zero releases all heap pages. Success returns 0. Invalid size returns -22, wrong or stale authority returns -13, and insufficient frame budget returns -12. On failure the old mappings and data survive. The caller supplies no physical address or target PTE.

The single CPU switches to the resident root for resize. The grow path zeroes new frames before access. Shrink removes the user leaf before scrubbing and freeing its frame. On task retirement the resident detaches the private root, invalidates translations, restores supervisor write access, clears the pages, removes arena aliases and returns the physical frames. PCID is disabled in this profile.

## Version 6 media

Use fresh 8 MiB media, 16,384 sectors of 512 bytes. Re-import signed application packages. The existing PZKEY004 signing policy and native TPM-TIS transaction order remain in use. The initial NV input now hashes ASCII R33F and the pinned 256-byte root. PZCAT006 and PZSEAL06 banks start at LBAs 192 and 208. Each of the 32 rows owns two 145-sector banks at 256 + 290 × row and 145 sectors later. Writes end at 9535. PZSRC006 names staging from LBA 9600. Staging is read-only to the resident.

The PZAPP006 layout follows the [prior header](../os33e/README.md) with version 6, 65,536 bytes of RX capacity from file offset 256, 4 KiB RO at 65,792 and 4 KiB RW at 69,888. The 256-byte signature at 73,984 authenticates the preceding bytes. Each package occupies 74,240 bytes. Unused RX pages stay absent. Padding in the last mapped RX page traps. The loader checks the complete package digest against the TPM-bound row before mapping.

## Reproduce

Use the R33-E QEMU/OVMF and swtpm lab environment, Python with cryptography, and the existing Q35 sbsign and virt-fw-vars test tools. Run from the repository root. All work disks, firmware enrollment keys and software TPM instances are disposable. The committed fixture JSON files contain only public moduli and signatures.

```sh
python -u os33f/vm_check.py
python -u os33f/heap_check.py
python -u os33f/lifecycle_check.py lifecycle
python -u os33f/lifecycle_check.py replay
python -u os33f/storage_check.py
python -u os33f/crash_check.py
python -u os33f/q35_check.py
python -u os33e/vm_check.py
python -u os33e/lifecycle_check.py lifecycle
python -u os33e/lifecycle_check.py replay
python -u os33e/storage_check.py
python -u os33e/crash_check.py
python -u os33e/q35_check.py
python os33f/repro_check.py
(cd os33f && sha256sum -c SHA256SUMS)
```

The last two commands check archived results and hashes. The Q35 signing certificate is regenerated on each run. The pressure and heap_limit profiles set the native frame budget to 31 and 13 respectively. Other profiles use the normal limit. The test suite selects a different pinned manager program for each interaction and preserves the catalog and package region across profile changes. Exact disk replay and interrupted-install retry additionally use byte-identical EFI and media.

Run the VM commands sequentially to avoid contention during the inherited resident polling check. For a new evidence set, first verify the archive. Then in a disposable repository copy redirect stdout and stderr from each VM command to the corresponding file under `os33f/`. The seven current runs use `scaling.log`, `heap.log`, `lifecycle.log`, `replay.log`, `storage.log`, `crash.log` and `q35.log`, in that order. The six predecessor runs use `regression.log`, then `regression_lifecycle.log`, `regression_replay.log`, `regression_storage.log`, `regression_crash.log` and `regression_q35.log`. Keep the `os33e/` reference files unchanged. Require success from every command and rerun `python os33f/repro_check.py` with assertions enabled. Timings, heartbeat counts and disposable signatures can change, so fresh logs have different file hashes.
