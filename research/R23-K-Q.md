# R23-K-Q — native exact lifecycle kit staging and publication

**Lab verified; not a production installer.** The KP 1.0.0 release stays frozen. A new 26,273-byte static ELF is authored directly in machine bytes through literal byte layout and relocation. It admits the exact 146,441-byte gzip and its exact 471,040-byte expansion, creates a private stage, independently verifies all 15 members (including installed verifier bytes against the embedded verifier), syncs, and requires a separate command for no-replace publication. Inspect is read-only. See [ABI](../r23kq/ABI.md).

## Evidence

| Check | Result |
|---|---:|
| New functional/interruption case groups | 423 |
| Targeted syscall denial checks | 7 |
| Retained prior cases | 4,003 |
| Total case groups/checks | 4,433 |
| Matched fresh process timings | 360 |
| Native executable bytes | 26,273 |
| C -O0 executable bytes | 31,224 |
| C -O3 executable bytes | 31,216 |

The case groups include three-way parity, native/C individual end-to-end runs, 132 deterministic compressed-byte mutation positions, invalid sizes/archives, name collisions, individual member content/length/mode/missing/link cases, directory integrity checks, lock conflict, failed output and real stopped-process SIGKILL before/after namespace operations. The separately generated test-only probe binaries are not shipped runtime. Targeted seccomp tests deny selected writable filesystem operations during inspect and selected prerequisite syscalls during stage/publish; not a general seccomp policy. Logs: [cases](../r23kq/run/cases.csv), [verification](../r23kq/run/verify.txt).

## Matched C comparison

C uses independently written scalar SHA-256 and system zlib for decoding, with the same embedded native KP verifier, identical archive/member policies and sync boundaries. C is comparison only and dynamically linked. Native uses the sealed KE decoder child; this is a workflow comparison, not an isolated instruction benchmark. Two repeats of 20 rotated matched groups for each command; 360 measured launches, fresh process wall time including Python subprocess harness/FD setup, archive input through pipe for stage. Stage creation/setup for publish/inspect and cleanup excluded from timing. All output and installed bytes checked outside timing.

| Workload | Native ms R1 / R2 | C -O0 ms R1 / R2 | C -O3 ms R1 / R2 |
|---|---:|---:|---:|
| Stage | 16.631 / 18.002 | 18.792 / 22.750 | 12.777 / 13.490 |
| Publish | 5.401 / 6.026 | 6.991 / 6.383 | 6.954 / 7.055 |
| Inspect | 5.551 / 5.953 | 6.694 / 5.983 | 6.582 / 5.788 |

Native is smaller than either stripped C executable, without counting C shared-library footprint. Native stage is slower than optimized C in both repeats; publish is faster in these runs, inspect is mixed against optimized C. No universal speed or memory superiority claim. [Raw samples](../r23kq/run/benchmark.csv).

## Boundaries and next work

Exact checksum pins establish this laboratory bundle, not a general archive format or a production signature chain. Stable caller-owned private namespace and cooperative lock required. Process death and injected sync failure are not physical power-loss proof. Failed operations can leave partial stage or already-published valid kit; inspect reports current observed state, not historical success or durability. No automatic promotion/deletion. Next proposed R23-K-R: explicit interrupted-install residue inventory and bounded retention/recovery, no implicit deletion or publication. Production acceptance and OS remain open.
