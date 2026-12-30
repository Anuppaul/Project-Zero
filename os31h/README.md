# R31-H — PZFS native record filesystem

The original record-native OS owns a native filesystem service on a separate explicitly admitted disposable ATA disk. The lab image executes a deterministic native namespace workload; the service image mounts/formats without demo mutations. All runtime routines are literal x86-64 bytes. Python is external placement and verification only.

## Build and verify

Linux x86-64, Python 3, QEMU system x86 and OVMF required. Existing QEMU/OVMF environment variables are respected. Build using `python3 -B os31h/layout.py DIRECTORY`; append `--service` for the mount-only image. Run `sh os31h/verify.sh` for cumulative regression, deterministic media, native host checks and actual VM recovery tests. `python3 os31h/fixture.py NEW_FILE` exclusively creates the disposable 2 MiB volume. Never attach a valuable or physical disk. The VM harness uses separate temporary firmware variables and boot/data media.

## PZFS v1 wire format

- 4096 sectors of 512 bytes; LBA 0 is exact `PZFSV001` header plus capacity, sector size and volume profile ID. Only LBAs 16–21 and 32–37 are writable.
- Each slot has one 512-byte commit and five body sectors. Body header `PZFSB001`, generation, record count, root ID 1 (four qwords), zero padding. Eight 256-byte records: qwords type/parent/name length/payload length; name at +32 (32B), data at +64 (192B). Directory=1, file=2, free=0. All unused bytes zero; parent lower ID and directory; root immutable; unique sibling names, nonempty, no NUL/slash or dot/dotdot.
- Commit `PZFSC001`, generation, FNV-1a64 body hash, complemented generation/hash, slot, version 1, checksum over first 56 bytes, zero padding. Slot parity (generation−1)&1. Checksum detects accidental corruption, not authenticity.
- Mount scans both complete slots, selects greatest valid generation. Only both slots completely blank format root generation 1; dirty pair with no valid slot fails closed. Generation overflow refuses rather than wrapping.
- Begin clones ACTIVE to WORK; mutation requires transaction. Commit validates WORK, clears inactive seal and flushes, writes five body sectors and flushes, writes new seal and flushes, then publishes ACTIVE. Failure stops service and retains old ACTIVE; abort discards WORK with no writes. Recovery writes nothing on mount.

## Native supervisor ABI

R15 trusted report, RBX/RBP/R12–R15 preserved. Control +0x19c000, ACTIVE/WORK/SCAN +0x19d000/+0x19e000/+0x19f000, REQ +0x1a0000. Supervisor RW/NX pages. RAX signed result. No arbitrary user pointer or user syscall ABI.

| Entry | Arguments | Success |
|---|---|---|
| fs_mount, fs_begin, fs_commit, fs_abort | none | 0 |
| fs_validate | RSI body | 0 |
| fs_hash | RSI bytes, RCX length | FNV64 |
| fs_create | RAX type, RBX parent, RCX name length | ID |
| fs_lookup | RBX parent, RCX name length | ID |
| fs_write | RAX ID, RCX payload length | 0 |
| fs_read | RAX ID | length |
| fs_stat | RAX ID | 0 |
| fs_rename | RAX ID, RBX parent, RCX name length | 0 |
| fs_remove | RAX ID | 0 |
| fs_list | RBX parent, RAX cursor | next ID or 0 |

Request name at +0, payload +32, output +256 (256B). Reads select WORK while transaction active, ACTIVE otherwise. Rejects preserve body/output. Remove only nonroot, empty directory if directory. Create chooses lowest free ID greater than parent; rename preserves ordered ancestry.

## Verified boundary

Single-CPU i440FX/OVMF ATA PIO, one fixed-size volume, up to eight records including root. No large-file extent allocator, arbitrary device attachment, concurrent writer, user filesystem ABI, physical power-loss or production certification. SIGKILL stops real QEMU at hardware breakpoints, then reboots exact backing bytes; host cache may preserve written but unflushed seal. See verification.log, regression.log, namespace_check.log, transaction_check.log, fixture_check.log and service_check.log.
