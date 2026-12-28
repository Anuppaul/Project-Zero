# R28-BX — actual candidate stdio process and loader footprint

External measurement harness; no delivered runtime modification. A new
R28-BR candidate reproduces the R28-BW SBOM and pinned package tree. An
instrumented temporary copy of the frozen Node client adds three parent-side
measurements: idle isolated Python before server creation, server immediately
after initialize, and after the workload before shutdown. The original client
and runtime files remain unchanged. Three sequential owned-server runs use
the actual frozen 63-case wire suite in a network namespace. All 189 cases
matched, with exact fixture and package inventory rechecks after the run.

The parent samples Linux smaps_rollup (RSS, PSS, private clean+dirty and swap)
and status VmHWM, then maps for unique file-backed ELF identities. Mapped
device/inode and metadata are checked against opened file bytes; candidate
ELFs independently match the SBOM. Host names are basename-only; candidate
paths are relative. The reported mapped ELF logical size is underlying
file bytes, not mapped resident bytes or full transitive dependency closure.
No unobserved mappings are interpreted as zero: the observed runs had no
unresolved file-backed mappings. Only two of four candidate ELF files were
mapped by this specific workload; other optional paths remain unmeasured.

| Phase | Median RSS KiB | Median PSS KiB | Median VmHWM KiB | ELF files |
| --- | ---: | ---: | ---: | ---: |
| Idle interpreter | 5,792 | 4,920 | 5,792 | 7 |
| Initialized server | 56,848 | 55,869 | 57,580 | 42 |
| After workload, before shutdown | 68,044 | 67,065 | 79,604 | 42 |

Three actual samples, not a guaranteed peak or minimum requirement. Largest
observed VmHWM was 79,712 KiB. Server mapped ELF logical bytes 46,003,912
(including host interpreter and libraries); idle 16,604,592. No swap was
observed at checkpoints. The measurements are only the owned Python server
process: Node client, transient native subprocesses, full cgroup/process-tree,
OS cache, and unseen workloads are excluded. Idle is a different fresh
process, not a no-import measurement of the same server. PSS varies with
sharing; VmHWM is kernel-reported and not a complete system peak.
No production comparison or target hardware/resource guarantee.

    ./r28bx/measure.sh /private/candidate-wheel-directory /private/certifi.whl /private/new-observation.json

New live samples are nondeterministic, validated structurally rather than
compared byte-for-byte to the recorded metrics. verify.sh checks the
original pinned evidence, source and offline refusal cases. No repeated
full historical regression or managed change. Production NOT_ACCEPTED.
