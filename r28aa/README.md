# R28-AA — Atomic native report admission receipt

Two distinct static direct-native executables, built from literal x86-64 bytes
with frozen SDK write_all and SHA-256 components. No compiler, assembler,
interpreter or runtime libraries required by either executable. The Python
layout/test harness is external only.

- [ABI and trust boundary](ABI.md)
- [Acceptance ledger feasibility](LEDGER.md)
- [Reproduction](verify.sh)
- [Source pins](SOURCE-SHA256SUMS) and [artifact pins](SHA256SUMS)
- [Actual summary receipt](summary-report.receipt), [profile receipt](profile-report.receipt)
- [Native author](native.txt), [publication](publication.txt), [fault](fault.txt),
  [actual Xorg](xorg.txt), [receipt inspector](inspect.txt)

Run from repository root: `./r28aa/verify.sh` (full prior replay),
or `./r28aa/verify.sh --new-only`. Production requirement deliberately exits
3 after supported checks; this is a bounded lab milestone, not a release.
Native inspector example: `./r28aa/fixtures/receipt-inspect.elf < r28aa/summary-report.receipt`.
Receipt publisher requires explicit authorized display and directory descriptors
as in ABI; no automatic environment discovery or file grants.
