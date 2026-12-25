# R23-K-L · Explicit native stage quarantine ABI (lab v1)
 
```
quarantine-native EXPECTED .pz-stage-<32 lowercase hex>
quarantine-native inspect EXPECTED .pz-stage-<32 lowercase hex>
```
 
FD3 must already authorize an owned mode-0700 parent directory (read-only or O_PATH); stdin ignored, stdout/stderr open. Exact arguments, EXPECTED canonical ASCII decimal 0..2^63-1 (generation is not incremented), stage name exactly 42 bytes. Close inherited FDs >=4; reopen parent and take nonblocking exclusive lifecycle flock. No implicit retry, stage execution, deletion, promotion or active-pointer mutation. Runtime direct native syscall code only, no interpreter/shared library.
 
## Quarantine
 
Require absent live KJ journal at entry and immediately before rename; independently parse exact committed state (absent = generation 0) and compare EXPECTED. Under parent lock, inventory at most 256 non-dot entries, require no ambiguity, valid current/previous if named, every stage independently exact frozen profile, every done/recovered journal valid exact intent/nonce and receipt with existing verified stage. Refuse pending, KI residue, unknown reserved names, missing receipt/stage, invalid stages, retired journal metadata/lock errors. Protect current, previous and every receipt, irrespective of generation. The selected stage must be a verified unreferenced orphan. Existing canonical KL retained names `.pz-kl-q-<32 hex>-<generation>` must have generation <= observed state and exact stage integrity; a retained name sharing selected nonce is refused. Ordinary unrelated names ignored but counted.
 
Open and retain selected root FD; compare owned mode/type + device/inode against verification and source immediately before rename. Use renameat2 RENAME_NOREPLACE within same parent to deterministic `.pz-kl-q-<source nonce>-<EXPECTED>`. Verify destination identity against held descriptor and fsync parent. Return 0 only after complete acknowledgement `QUARANTINED <destination>\n` in one bounded record (short writes handled; a failing writer may observe prefix). Return 1 without diagnostic on refusal/error/uncertain acknowledgement, preserve any already-renamed destination. No automatic rollback/purge. Destination basename retains explicit source nonce and expected generation, not authenticated action history.
 
## Explicit read-only inspect
 
Same FD3 lock, exact generation/name to derive specific destination. Does not require current state matching historical EXPECTED and does not enumerate unrelated entries. If only source exists and independently verifies, `SOURCE <stage>\n`; if only exact derived destination exists and verifies, `OBSERVED <destination>\n`. Both, neither, wrong metadata/integrity or lookup errors: exit 1, no acknowledgement. This reports observed evidence only; it cannot prove when or by whom rename occurred, or that the earlier acknowledgement or parent fsync succeeded. No filesystem mutation, no automatic resume.
 
## Boundaries
 
Stable caller-owned trusted private namespace and quiescent stages required. Parent lock excludes cooperating KI/KD mutation. KJ can create/retire its journal between independent locks: absence checked before scan and before rename. Existing live work conservatively blocks. A KJ that starts after absence check cannot create a stage or mutate KD state while parent lock held; this is not hostile same-UID concurrency protection. Names and exact data are not authenticated monotonic state across restores; filesystem reads may affect atime; no hard arbitrary I/O deadline. Parent fsync requests rename durability, not physical power-loss proof. Existing frozen KK inventory recognizes KL retained names as UNKNOWN_RESERVED; KL itself validates them before further quarantine. No physical Ubuntu acceptance, production signing or garbage collection claim.
