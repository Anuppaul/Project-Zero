# R28-AL — Native recovery inventory and independent state classification

Bounded cloud candidate. R28-AK leaves journal-only or paired states at
interruption boundaries. Two new read-only tools enumerate names across the
explicit directories and independently classify one selected name. They
never create, remove, rename, sync or change a target file. Existing publisher,
recovery, release artifacts and frozen acceptance baseline unchanged.

| Literal native static ELF | Bytes |
|---|---:|
| inventory-classify.elf | 8,133 |
| inventory-names.elf | 3,717 |
| Total | 11,850 |

Inventory returns a canonical sorted union of at most 256 supported basenames,
with no duplicates and no changes to borrowed directory stream positions.
Per-name classification separately reports absent, structurally/content valid,
invalid/unadmitted, or indeterminate for journal and bundle; a pair can be
matched or mismatched without claiming durability, authentication or witness.
This is a two-tool interface, not an atomic batch snapshot across directories.

50 candidate groups: 36 inventory/classification/fault/race cases, 4 actual
private Xorg cases and 10 installed native-author cases. Both selectors and
3,120 row limit, all journal and bundle byte mutations, complete 3x3
absent/valid/invalid matrix, actual kernel fault and concurrent read-boundary
mutation, 256-name cap, unsupported-name refusal and real workflow journal-only
residue. No external acceptance promotion.

Run `./r28al/verify.sh` (existing lab dependencies, private namespace,
Xorg and seccomp user notification required). `--new-only` skips frozen
chain replay; `--require-external` fails closed (3) after lab verification.
See [ABI](ABI.md). Literal byte layout and frozen SDK components; Python
only external layout and evidence. No automatic cleanup/recovery or
physical power-loss claim.
