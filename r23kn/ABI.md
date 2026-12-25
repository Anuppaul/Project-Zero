# R23-K-N · Explicit generation-guarded quarantine restoration (lab v1)

```
restore-native EXPECTED_CURRENT .pz-kl-q-<32 lowercase hex>-<retained generation>
restore-native inspect .pz-kl-q-<32 lowercase hex>-<retained generation>
```

FD3 authorizes an owned mode-0700 parent directory (read-only or O_PATH); stdin ignored, stdout/stderr open. Exactly two arguments. Both generation values are canonical ASCII decimal 0..9223372036854775807; no leading zero except zero. Retained name is 43..61 bytes and the original stage basename is derived as `.pz-stage-<32 lowercase hex>`. Expected current generation and encoded retained generation are independent; an older retained generation is permitted, never a future one. Close inherited FDs >=4, reopen parent with no-follow flags, acquire nonblocking exclusive lifecycle flock. No decoder/interpreter or shared runtime.

## Mutation
- Refuse any live KJ journal at entry and immediately before transfer. Independently parse exact committed state (absent means generation 0), validate every observed canonical stage and retained tree against the 33 frozen files and 9 directory nodes, validate all retired journal intent/receipt identity and nonce. Bound all non-dot entries to 256.
- Apply KM-equivalent global ambiguity checks: malformed state, missing named current/previous, invalid stage/retained tree, unknown reserved entry, KI/pending residue, invalid/unidentified/busy journal or missing original receipt stage, future retained generation, original-stage/retained coexistence, duplicate retained nonce, active/previous or journal receipt references to retained original. Any ambiguity anywhere refuses mutation, even when the selected record itself is healthy.
- Require the exact selected retained name, canonical state/absent and matching EXPECTED_CURRENT, intact frozen bytes and no conflicts. Open and retain its root FD; verify selected tree root dev/ino/mode/UID against held identity and source lookup immediately before transfer.
- Issue exactly one within-parent renameat2 with RENAME_NOREPLACE. Verify destination identity, fsync parent, then emit `RESTORED <original stage>\n`. Do not write active state, launch a stage, delete any content, or auto-promote. The original directory inode and every child remain unchanged.
- Exit 0 only after full acknowledgement; exit 1 for refusal/uncertainty/error. No stderr diagnostic. A failing writer may observe partial output; rename may already have occurred. Do not automatically retry. Destination collision never overwrites. No automatic rollback.

## Explicit read-only pair inspection
Same parent authority and lock; exact retained basename only. Does not use current-generation guard and does not enumerate unrelated paths. If only the exact retained name exists and verifies, `RETAINED <retained name>\n`. If only the derived original stage exists and verifies, `OBSERVED_STAGE <original stage>\n`. Both, neither, wrong metadata/integrity or lookup error: exit 1. No fsync/rename or mutation. This is local observation, not proof of a completed historical restore, and it does not establish global eligibility, provenance, activation, or prior sync success. Use KM inventory for global observation.

## Boundaries
Requires a stable trusted caller-owned private namespace, quiescent stage contents, and cooperating lifecycle writers. Parent lock excludes KI/KD cooperating writes; live KJ absence checks conservatively block existing work. No guarantee against hostile/noncooperating same-UID renames or content changes between syscalls; identity checking detects mismatches but cannot make the entire namespace transaction atomic. Reads may change atime. No arbitrary I/O deadline. Parent fsync requests durability of directory rename, not physical power-loss proof or re-sync of every data file. Retained basename and frozen bytes are not authenticated provenance. Restoration removes the retained namespace entry by moving it (not deleting data); historical audit evidence is not retained by this operation itself. Production signing, generalized release catalogs and physical Ubuntu acceptance remain separate.
