# R31-L — native release installation, update, rollback and qualification

Original record-native architecture. The firmware-stage native x86-64 release manager and transaction engine are literal instruction bytes; no compiler, assembler, language VM or existing OS runtime. Python performs **external** deterministic PE/GPT/FAT placement and independent testing only. UEFI BlockIO and image services are platform interfaces, not the resident OS.

## Artifacts and reproducibility

- `deployment.img.gz`: pristine 64 MiB deployment disk, provisioned GPT/FAT32 ESP containing boot-only manager, separate raw release partition; no activated OS payload.
- `install.img.gz`, `update.img.gz`, `rollback.img.gz`: separately built native operation media, each boots its fixed operation and stops after a receipt.
- `RESIDENT-L.EFI`: native resident version 2. Version 1 is the exact prior R31-K EFI. Version 2 intentionally differs in the versioned resident-ready receipt (same functional OS foundation); this tests a real changed binary, not a claimed new resident feature. Both permit byte-exact bodies only.
- `python3 -B os31l/build_release.py DIRECTORY`: rebuilds all manager EFI files and gzip images. The four raw manager EFIs are embedded in the published images; separate large duplicate raw files are not necessary in the repository.
- `sh os31l/verify.sh`: inherited full suite, reproducibility, native transaction CPU oracle, actual VM lifecycle and crash/retry checks. Use the existing QEMU and OVMF environment variables (see prior milestone). All tests use disposable regular-file disk copies; never attach a valuable disk.

## Deployment profile and native transaction

64 MiB disk, 131072 sectors, BlockIO 512 bytes, unique visible whole writable disk, exact 512-byte PZRELID1 marker at LBA100000 (last block 131071, remaining zero). ESP ends at 99999; release partition 100000..112303. Selector only reads/writes the fixed release extents. All operation modes preserve the ESP, GPT copies and unrelated bytes. Management media is separate and never written. Boot-only manager is installed on the provisioned ESP before the native application payload installation; install writes the actual resident OS and atomically publishes its first activation record. This is not blank-device partition formatting.

Two exact 2 MiB slots start at LBAs 100016 and 104112, containing release file plus zero padding. Metadata copies at 100001 and 100002 are one sector each: PZREL001, unsigned positive generation within signed-64 bound, active/previous version, complements, copy parity, FNV-1a of first 64 bytes, zero padding. The native manager checks full canonical records and compares the entire selected payload to immutable in-image bytes, not just a checksum. FNV detects incidental metadata damage; it is not a cryptographic signature or anti-rollback anchor.

Install: both metadata sectors must be zero; write/flush/exact readback v1 then write/flush/exact readback generation 1. Update: require active v1, write/flush/readback v2, commit alternate record. Rollback: require exact prior version and publish new record only. Boot chooses newest viable record, falling back to older valid record with exact payload; never mutates disk. Refuse mutations when a newer structurally valid record has a corrupt payload, to avoid implicit reactivation. Invalid/dirty virgin state, exhausted generations, absent/ambiguous visible disk and invalid geometry refuse. A flush/readback failure after a record write can still leave a recoverable committed state; do not confuse failure receipt with proof of no persisted write.

UEFI LoadImage/StartImage executes the *readback-selected* EFI; resident readiness, task/SDK results and UART prove actual execution. Management success alone is not an OS boot receipt. No public network or physical disk is part of the test.

## Qualification boundary

The fixed operation media and exact permitted releases qualify VM release mechanics; not general installers, arbitrary future releases, signed release authorities, malicious-device authentication, Secure Boot, physical power-loss atomicity or physical hardware. The original OS-12 gate includes physical/security qualification, so the full ledger is not yet 12/12. See [research evidence](../research/R31-L.md). Initial duplicate test had an unattached-to-firmware second drive; actual two firmware-visible drives fixed the test topology, not runtime logic. Both initial and corrected logs retained.
