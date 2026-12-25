# R23-K-K · Native installation reconciliation and inventory
 
Lab verified, frozen parent `ac0bdbbedc11f3d49fc1c1a8b783c50a6aa2934c`.
 
```
Authorized FD3 → read-only parent lock → canonical active state
                          │
                   bounded inventory scan
                          │
     identity/nonce + receipt checks → independently verify each stage
                          │
       current / previous / referenced / orphan / unresolved
                          │
                     binary report
```
 
No stage execution, implicit promotion, deletion, repair or rollback. Live journal lock conflicts classify BUSY; markerless/malformed retained records INVALID; no receipt UNIDENTIFIED. Pending and KI residue UNEXAMINED, unknown reserved names suppressed. Missing active/previous/receipt candidates and separate integrity statuses make inconsistency visible. Orphan is observational, not permission to delete. Fixed 256-byte header and 160-byte records, maximum 256 entries, safe refusal on overflow.
 
## Byte provenance and comparison size
 
| Implementation | Executable bytes | Separately installed runtime bytes |
|---|---:|---:|
| Project Zero native static | 185,076 | 0 |
| C GCC -O0 stripped (dynamic) | 199,040 | 2,220,888 |
| Optimized C GCC -O3 stripped (dynamic) | 199,040 | 2,220,888 |
 
Each embeds 173,021 identical frozen fixture bytes (31 R23-A profile files plus exact R23-B/C tools). Native remainder 12,055 bytes includes static ELF layout, original literal instructions, constants and pinned KB canonical parser 604 bytes. Native SHA-256 `1797016edf0802cdd53595d438b76119ddc22291b42e1d2eae69759c42451ce6`. Byte-for-byte reproducible ELF and hex checked. GCC 14.2.0 only for comparison, never native runtime. Two C builds use identical conventional source/fixture, same output ABI and logical checks, generic x86-64 dynamic libc with -O0 and -O3 (no LTO or host-specific tuning). Baseline installed dependency sizes are libc and loader, not mapped/peak memory. [Build evidence](../r23kk/run/comparison-build.txt).
 
## Verification
 
| Suite | Passed |
|---|---:|
| KK native/C-O0/C-O3 exact report parity | 362 |
| Seccomp allowlist read-only check (native) | 1 |
| Frozen KJ functional/interruption | 83 |
| Frozen KJ signed mutation/refusal/recovery | 2,368 |
| Frozen KI functional/interruption/integration | 164 |
| **Total** | **2,978** |
 
362 distinct fixtures tested with all three implementations (1,086 execution checks, not counted as 1,086 distinct cases). Actual KJ three installs and KD rollback, orphan and valid receipt cases; byte flips, size/mode/missing per 33 files, directory mode/extra per nine directories, link/FIFO refusals, state malformed/128 sampled bit flips, missing current/previous, intent identity and nonce, malformed/missing receipts, journal link/mode, actual KJ SIGSTOP and SIGKILL boundaries and explicit recovery. Busy live journal and parent lock, O_PATH/invalid authority, residue and newline/long unknown names, exact 256-entry output and 257 refusal, actual /dev/full. Every parity case checks no unexpected filesystem content/metadata changes (excluding atime and ctime; atime may change as kernel read bookkeeping). Initial native scanner copied names after its zeroed buffer; fixed by restoring destination before enumeration and reran all suites. Initial C strict warnings caught a signedness comparison, corrected before benchmarks.
 
Seccomp external test proved mkdir and writable-open denied and exact native report under allowlist that disallows filesystem mutation and restricts writes to stdout. strace ptrace denied in this lab; no tracing claim. [Cases](../r23kk/run/cases.csv) · [Verify](../r23kk/run/verify.txt) · [Read-only evidence](../r23kk/run/readonly.txt) · [Trace blocker](../r23kk/run/trace-blocked.txt).
 
## R23-K-L correction (C comparison only)

Generation 1 with non-null previous was wrongly accepted by original C parser but correctly refused by pinned KB native parser; found while adding KL cases. C parser now requires generation >=2 when previous exists, regression added and all 362 KK cases repeated. Native binary unchanged. Benchmark below rerun with corrected C binaries; original [timing](../r23kk/run/benchmark-original.csv), [summary](../r23kk/run/benchmark-original-summary.txt) and [build](../r23kk/run/comparison-build-original.txt) retained.

## Matched three-way performance
 
Linux 6.18.64 x86-64 lab. Two repeats × three frozen workloads × 20 matched groups × three implementations = 360 timed fresh launches. Empty parent, two stages with two receipts, twelve stages with ten done receipts, one unidentified recovered journal and one KI residue. Preconditioning outside timing; rotating/reversed implementation order, exact report checked on every launch. Native/C both perform independent exact file and directory checks, C uses conventional libc directory enumeration; baseline dynamic loader startup included. Fresh process launch wrapper included in all. Numbers are medians (repeat 1 / repeat 2).
 
| Workload | Native wall ms | C -O0 wall ms | C -O3 wall ms |
|---|---:|---:|---:|
| Empty | 1.785 / 1.702 | 2.218 / 2.381 | 2.298 / 2.267 |
| Two stages | 1.770 / 1.881 | 2.460 / 2.529 | 2.388 / 2.394 |
| Twelve stages | 3.248 / 3.081 | 3.500 / 3.525 | 3.506 / 3.454 |
 
| Workload | Native wait4 CPU ms | C -O0 CPU ms | C -O3 CPU ms |
|---|---:|---:|---:|
| Empty | 1.257 / 1.179 | 1.712 / 1.835 | 1.892 / 1.766 |
| Two stages | 1.382 / 1.424 | 2.124 / 2.093 | 2.033 / 1.954 |
| Twelve stages | 2.683 / 2.652 | 2.959 / 2.975 | 2.948 / 2.901 |
 
Native lower median wall/CPU in all matched cells, not universal performance claim. Optimized C was not consistently faster than unoptimized C on these short kernel-I/O-heavy workloads; comparison kept as measured. wait4 maxRSS medians about 15,146–15,224 KiB identical within matched workload, launch ancestry contamination; no memory advantage claimed. [Raw timing](../r23kk/run/benchmark.csv) · [Summary](../r23kk/run/benchmark-summary.txt).
 
## Limitations and next
 
No physical power-loss, hostile same-UID namespace, authenticated monotonic history, arbitrary I/O deadline, production signing or Ubuntu physical acceptance. Parent exclusive read-only lock excludes cooperating KI/KD writers; journal shared lock detects KJ currently holding journal, but KJ can make progress between independent locks. Inventory is not global atomic history. Valid stage means exact frozen lab profile, not arbitrary release authorization. Orphan is not safe-to-delete, unknown journal contents not traversed. Next R23-K-L: explicit native generation-guarded quarantine of selected verified unreferenced stages with no-replace retirement, never automatic purge, active/previous/receipt protection and independent crash recovery tests.
