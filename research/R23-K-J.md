# R23-K-J · Native end-to-end synchronized installation and guarded activation
 
**Lab verified, not production release.** Frozen parent R23-K-I: `2325ec56381e0084080e58af8f78919ca16a2fd2`.
 
```
Authorized FD3 + signed record + expected generation
           │
     KD status (independent current verification)
           │
     durable identity-bound intent
           │
     KI signed synchronized private stage
           │
     durable receipt → STAGED acknowledgement
           │
     KD independent verification + generation CAS
           │
     no-replace journal retirement + parent fsync
           │
     ACTIVE acknowledgement
```
 
Explicit recover validates journal identity/exact metadata, calls KI recovery and KD recovery, reports observed current state without activating, and retains retired journal. Missing receipt does not identify a stage, and CLEAN does not prove no prior activation. Unknown or malformed journals are never deleted. No implicit promotion, rollback, retry, or garbage collection.
 
| Byte provenance | Bytes |
|---|---:|
| Exact embedded KI | 55,202 |
| Exact embedded KD | 16,253 |
| Exact embedded KB parser | 604 |
| Coordinator, ELF header and data | 7,713 |
| **Static native executable** | **79,772** |
 
SHA-256 `ab645295ac9189a99ae7dd6fe679ae9414a846b03b1b204a42af0b2b900f508f`. Rebuilt identical, hex identical, manifest verified. Static parent, no ELF interpreter; existing nested E loader/libc/libsodium installed dependency footprint 2,596,384 B unchanged. Native instructions are literal byte definitions; no compiler or assembler. Layout and test/benchmark are external Python. During development the initial replacement acknowledgement validation lost the previous-stage pointer across a string comparison; corrected by preserving the parser result and reran replacement, rollback and mutation tests. Test-only fault file naming collision fixed before final suite.
 
## Verification
 
| Suite | Passed |
|---|---:|
| KJ functional, real SIGKILL probes, sync faults, consumer and rollback | 83 |
| KJ signed mutation + explicit recovery | 2,368 |
| Frozen KI functional regression | 72 |
| Frozen KI interruption/no-replace regression | 60 |
| Frozen KI integration/fsync error regression | 32 |
| **Total** | **2,615** |
 
Four sequential installations verify exact current/previous state and retained receipt, independent KD status and exact staged bytes; stale and malformed generations, invalid arguments, malformed signature, wrong parent mode and journal symlink are rejected. Every bit in the 256-byte signed envelope (2,048), 300 sampled payload bit flips and 20 multibyte mutations were compared to independent signed oracle, each refused and recovered without activation, then original directory state checked. Seed 2310. Separate test-only native SIGSTOP probes followed by actual SIGKILL at seven journal/stage/acknowledgement boundaries on both empty and nonempty current state. Markerless residue preserved, missing receipt classified UNIDENTIFIED, receipt known but not current classified NOT_CURRENT, post-activation classified ACTIVE. Retired journal absent from live transaction name; explicit recover CLEAN. Tests deliberately mutate intent identity, metadata, receipt format, collide with retained name, preserve unknown data, check live journal lock, independent candidate tamper verification, and intervening KD activation after staged acknowledgement to exercise actual generation CAS. Real /dev/full before activation and closed pipe after staged acknowledgement verify distinct acknowledgement uncertainty semantics. Three test-only fsync(-1) EBADF injections exercise intent, receipt and retirement boundaries; not physical storage error injection. Independent J-C consumer commit/snapshot/check and KD rollback validate the actual installed active stage and preserved data/reverted stage. No fault probes shipped as native runtime.
 
[Case results](../r23kj/run/cases.csv) · [Mutations](../r23kj/run/mutations.csv) · [Rebuild and regression log](../r23kj/run/verify.txt). Verify-script repetitions not double-counted.
 
## Healthy matched timing
 
Linux 6.18.64 x86-64 disposable lab. Fresh processes, two repeats × two initial generations × 20 pairs × two implementations = 160 launches. Same pinned KI/KD native children, same signed fixture and intent/receipt/activation/retirement ordering, alternating pair order. Preconditioning and independent output/stage verification outside timed window. External Python healthy-path comparator invokes child executables by repository path, uses subprocess and ordinary rename in disposable private parent rather than sealed memfds and no-replace; not an equivalent negative-path or security implementation. Fresh interpreter overhead included; no C comparison.
 
| Initial generation | Native wall medians (ms) | External wall medians (ms) | Native wait4 CPU medians (ms) | External CPU medians (ms) |
|---|---:|---:|---:|---:|
| 0 | 15.385 / 13.304 | 55.643 / 45.705 | 14.345 / 12.317 | 54.871 / 45.048 |
| 1 | 15.708 / 16.560 | 50.173 / 47.899 | 14.939 / 15.597 | 49.516 / 47.140 |
 
[Raw timing](../r23kj/run/benchmark.csv) · [Summary](../r23kj/run/benchmark-summary.txt). wait4 maxRSS medians near 14.8 MiB for both, affected by launch ancestry; no RSS advantage or parent-only/peak memory claim. Results apply only to matched healthy lab workload.
 
## Limitations and next
 
FD3 and stable caller-owned private namespace are required. Journals are identity-bound evidence, not hostile same-UID authentication or authenticated monotonic state across full restore. Child wait timer does not bound arbitrary filesystem or stdout. Recovery observes state at KD child acknowledgement, not a global atomic history; an independently authorized later KD mutation can change it. Crash after stage transfer before receipt can leave unidentified verified stage; markerless journal is ambiguous and retained. Retired journals and orphan stages accumulate, intentionally no deletion. Physical storage power-loss, production signing/key rotation, Ubuntu physical acceptance, stable SDK, AI integration, overall release and OS remain open. Next R23-K-K: read-only native installation reconciliation/inventory of journal, retained receipts and active state with independent verification; explicit ambiguity reporting, no automatic promotion/deletion.
