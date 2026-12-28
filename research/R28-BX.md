# R28-BX: Actual candidate process and loader footprint

Actual same-host optional Python stdio server footprint: three sequential 63-case wire runs (189 cases), nine parent-side checkpoints; median idle/initialized/post-workload RSS 5,792/56,848/68,044 KiB, PSS 4,920/55,869/67,065 KiB; largest sampled kernel VmHWM 79,712 KiB. 42 server mapped ELF files (46,003,912 logical bytes; two candidate ELFs validated against SBOM), zero unresolved file-backed mappings. Exact fixture and candidate rechecked; 12 evidence groups, strict production exit 3. Single process only; no native core, tree/cgroup, target-host or production resource guarantee.

- [Scope and replay](../r28bx/README.md)
- [Raw observations](../r28bx/observation.json)
- [Verification](../r28bx/verify.txt)
- [Owner boundary](../r28bx/OWNER.md)

Next: separate native runtime footprint from optional host adapter/process-tree cost and qualify bounded resource-budget evidence. Production NOT_ACCEPTED.
