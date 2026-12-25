# R23-K-L · Explicit native generation-guarded stage quarantine
 
Lab verified, frozen parent `28e02adf4e9f4e26a9f5bb1c898c3ae634886cde`.
 
```
Authorized FD3 + explicit EXPECTED + selected stage
                │
       exclusive lifecycle lock
                │
    canonical state + no active/pending ambiguous work
                │
  verify complete scope + all receipt references + candidate
                │
       selected verified orphan only
                │
       identity check → no-replace rename
                │
       verify destination identity + parent fsync
                │
       acknowledge exact retained destination
 
 Explicit inspect: SOURCE / OBSERVED / refusal, no mutation
```
 
Never deletes a stage, changes active state, executes stage code or automatically retries/promotes. Existing live journal, ambiguous residue, missing/corrupt current/previous/receipt stage, malformed or busy retained records, unverified stage (even unrelated) and stale generation refuse. Exact frozen KL quarantine names are independently reverified, future generation or duplicate selected nonce refused. A deliberate selected rename preserves tree bytes and identity with name encoding source nonce and expected generation. Inspect is observation, not proof of history or fsync success. [ABI](../r23kl/ABI.md).
 
## Byte provenance and C comparison
 
| Implementation | Executable bytes | Separately installed runtime bytes |
|---|---:|---:|
| Project Zero native static | 187,164 | 0 |
| C GCC -O0 stripped (dynamic) | 203,152 | 2,220,888 |
| Optimized C GCC -O3 stripped (dynamic) | 199,056 | 2,220,888 |
 
Shared frozen 173,021 fixture bytes, pinned KB parser 604 bytes, reuses KK literal scan/verification and adds explicit argument, identity, retirement and inspect code. Native total remainder including data/ELF overhead is 14,143 bytes. SHA-256 `8d158ed579a278621d7f8913b1d1e48254bc595653be3bc1b1f09349e9611bd1`, exact rebuild and hex verified. No compiler or assembler for native. C GCC 14.2.0 baseline builds same fixture and guards, generic dynamic libc, -O0 and -O3, no LTO or machine-specific flags. Installed loader/libc sizes are not RSS. [Comparison build](../r23kl/run/comparison-build.txt).
 
## Verification
 
| Suite | Passed |
|---|---:|
| KL distinct guarded quarantine cases (three-way checks plus native fault probes) | 261 |
| KL seccomp restricted mutation check | 1 |
| Corrected KK parity (includes generation-one regression) | 362 |
| KK read-only seccomp check | 1 |
| Frozen KJ/KI regressions | 2,615 |
| **Total** | **3,240** |
 
Actual three KJ installs + KD rollback preserve all receipts and stage references; a separately KI-created orphan can be quarantined. Four healthy generations including 0 and maximum signed 64-bit value 2^63-1, two sequential quarantines, inspect/retry, invalid args, stale generation, missing/corrupt active/previous/current, retained journal identity, nonce, missing receipt stage, malformed/locked records, unresolved actual/live KJ, content/size/mode/missing each of 33 files, every directory mode/count, symlink/hardlink/FIFO, ordinary entries, 256 exact success/257 refusal, wrong parent authority and mode; confirm inode/content tree unchanged except selected root rename. Exact matched outcomes in all common cases. Separate actual native SIGSTOP/SIGKILL before rename, after rename and after sync; real no-replace collision created by test harness after preflight while stopped; native EBADF fsync test-only injection; actual /dev/full and closed-pipe EPIPE after rename for all three implementations. Inspect read-only resolves observed source vs retained destination, refuses both/neither/corruption. No probe binaries shipped. Seccomp test denies mkdir, writable-open, overwrite rename and unlink while allowing only native no-replace rename and fsync plus read-only syscalls.
 
During validation, synthetic generation-one state with previous exposed an existing KK C baseline semantic discrepancy: native KB/KD correctly refused, C accepted. Fixed both KK and KL C baseline parsers (gen>=2 when previous non-null), included dedicated regression and repeated KK benchmark, keeping original timing/build files. Native KK unchanged. Initial test fixture corrected to legal generation-one state; nondeterministic KJ stage name case labels replaced by stable indices for byte-identical case log. Final acknowledgement combined into one bounded record; all final tests and timings rerun. [Cases](../r23kl/run/cases.csv) · [Authority](../r23kl/run/authority.txt) · [Verification log](../r23kl/run/verify.txt) · [Corrected KK report](R23-K-K.md).
 
## Matched healthy fresh launches
 
Linux 6.18.64 x86-64 lab. Two repeats × three workloads × 20 groups × three implementations = 360 timed launches. One stage/gen0, three stages/gen2 with protected current/previous receipts, twelve stages/gen10 with protected receipts and one earlier retained quarantine. Same fixture restored by external harness after each run outside timing, exact root inode/content and whole parent checked, alternating/reversed order. Includes real renameat2 and parent fsync plus startup, no comparison with production storage latency. Median repeat 1 / repeat 2:
 
| Workload | Native wall ms | C -O0 wall ms | C -O3 wall ms |
|---|---:|---:|---:|
| One stage | 1.977 / 2.295 | 2.569 / 2.849 | 2.555 / 2.836 |
| Three stages | 2.412 / 2.440 | 3.132 / 3.031 | 3.143 / 2.759 |
| Twelve stages | 3.831 / 3.746 | 4.191 / 4.081 | 4.315 / 4.265 |
 
| Workload | Native wait4 CPU ms | C -O0 CPU ms | C -O3 CPU ms |
|---|---:|---:|---:|
| One stage | 1.506 / 1.504 | 1.971 / 2.066 | 2.050 / 1.995 |
| Three stages | 1.718 / 1.857 | 2.481 / 2.408 | 2.423 / 2.258 |
| Twelve stages | 3.111 / 2.936 | 3.460 / 3.296 | 3.584 / 3.484 |
 
Native lower median wall/CPU in all measured cells; C O3 not uniformly faster than C O0 on syscall-heavy short workloads. No universal speed claim. wait4 maxRSS medians 16–21 MiB affected by launch ancestry and identical within groups; no RAM advantage claim. [Raw timing](../r23kl/run/benchmark.csv) · [Summary](../r23kl/run/benchmark-summary.txt).
 
## Limitations and next
 
Trusted stable private namespace, no hostile same-UID protection or authenticated history, no arbitrary I/O deadline. Parent lock excludes cooperating KI/KD changes but not all KJ journal preparation; live journal absence checked before scan and immediate pre-rename, and new KJ cannot create stage or commit active while parent is locked. Actual live-crash and fsync requests do not prove physical power-loss durability. Inspect cannot prove when rename occurred or prior fsync. Existing standalone KK frozen inventory reports KL retained names as unknown reserved, so it remains conservative. Next R23-K-M: native inventory/reconciliation extension for KL retained evidence, exact provenance/ambiguity and compatibility coverage without automatic deletion.
