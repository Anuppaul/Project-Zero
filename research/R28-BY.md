# R28-BY: Native and optional process-tree resource evidence

18 exact native build/inspect operations via fixed direct dispatcher; 321 post-exec live samples (106 dispatcher/215 sealed memfd), small build max sampled RSS 856 KiB, 1 MiB build max 3,120 KiB RSS/PSS; wait4 maxrss 18,192 KiB may include pre-exec launch high-water. Two actual 63-case wire suites, 1,138 process-tree samples (1,120 complete observed, 18 raced), max observed complete RSS 156,896 KiB. Four illustrative lab budget checks pass and 11 evidence groups; no cgroup peak, equivalent performance comparison, hard memory budget or production guarantee.

- [Scope and replay](../r28by/README.md)
- [Raw observations](../r28by/observation.json)
- [Verification](../r28by/verify.txt)
- [Owner boundary](../r28by/OWNER.md)

Next: qualify explicit native resource bounds and failure containment on supported lab target, separately from optional process-tree accounting. Production NOT_ACCEPTED.
