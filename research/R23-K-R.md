# R23-K-R — bounded native interrupted kit installation recovery

A new 9,100-byte static machine-byte authored Linux x86-64 tool independently classifies the fixed KQ stage, final installation and three retained slots. All 15 file content hashes (including the verifier) and all 11 directory nodes are checked. It accepts explicit identity-guarded no-replace transfers, never deletes or publishes, and leaves incomplete residue available for examination. Exact retained kits can be restored to the KQ staging name, but publication remains a separate KQ operation. The frozen KP and KQ binaries are unchanged. See [ABI](../r23kr/ABI.md).

## Evidence

| Check | Result |
|---|---:|
| New functional/interruption/decoder case groups | 224 |
| Targeted syscall denial checks | 8 |
| Retained prior case groups/checks | 4,433 |
| Total case groups/checks | 4,665 |
| Matched fresh process launches | 360 |
| Native executable bytes | 9,100 |
| C -O0 executable bytes | 18,880 |
| C -O3 executable bytes | 18,816 |

Three-way parity covers exact/partial/unsafe/absent roots, all fixed slots, every file corruption/missing/mode/size/link condition including verifier, directory metadata/count, stale/incorrect/malformed guard, slot exhaustion, final blocking, unsafe other slot, contention and FD authority. Explicit moves preserve source inode and subtree bytes/metadata without deletion. Real SIGKILL of KQ at five checkpoints followed by retained recovery, KQ restart and separate publication succeeds. Separate test-only KR probes exercise both transfer directions before/after rename/sync, genuine late destination collision and injected sync failure; stdout failure is observed with retained namespace. Targeted seccomp tests confirm inspect requires no writable filesystem open, namespace change, sync, memfd or execveat; selected failed syscalls refuse or yield conservative UNVERIFIED observation. These are not a comprehensive sandbox. Optional external report decoder also tested. [Cases](../r23kr/run/cases.csv) · [Verify](../r23kr/run/verify.txt).

## Matched C comparison

C independently implements the same fixed catalog validation with scalar SHA-256, libc directory enumeration, same identity guard/no-replace move and same fsync boundary. Native reuses the frozen raw SHA-256 routine and direct syscalls; no shared runtime libraries. C executables are stripped and dynamically linked. Two repeats, 20 rotated groups per workload, fresh process wall time including external harness and FD setup; setup and cleanup outside timing. Inventory workload includes three exact trees and one partial retained tree; retain moves a partial stage; restore moves exact retained kit and revalidates. Actual output and identity/content checked outside measured time.

| Workload | Native ms R1 / R2 | C -O0 ms R1 / R2 | C -O3 ms R1 / R2 |
|---|---:|---:|---:|
| Inventory | 12.135 / 9.051 | 30.743 / 26.332 | 11.211 / 9.339 |
| Retain | 2.623 / 1.883 | 3.063 / 2.612 | 2.549 / 2.280 |
| Restore | 8.372 / 7.009 | 20.182 / 18.054 | 7.777 / 6.439 |

Native is 51.64% smaller than stripped optimized C executable, excluding separate C shared-library footprint. Native beats unoptimized C in all six measured median cells; optimized C restore is faster in both repeats, inventory and retain are mixed. No universal speed or memory win claim. [Raw data](../r23kr/run/benchmark.csv).

## Boundaries and next milestone

Five fixed names, no enumeration of unrelated names, maximum three retained slots. Exact status is content observation, unverified includes I/O failure; neither provenance nor proof of history. Incomplete slots cannot be restored with this tool, and there is no eviction when slots are exhausted. Root identity guard is not authenticated and cannot prevent inode reuse or hostile concurrent changes; parent advisory lock requires cooperating callers. No recursive sync of retained residue, no automatic promotion, and physical power-loss and production signing remain pending. Next proposed R23-K-S: separately versioned native installation/recovery command distribution integrating the KQ and KR tools, with clean-host end-to-end deployment acceptance, without altering frozen KP/KQ/KR or conflating lab readiness with production.
