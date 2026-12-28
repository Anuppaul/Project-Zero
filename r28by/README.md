# R28-BY — native execution and optional process-tree resource evidence

External measurement tooling, no native runtime modification. Fresh isolated
29-package candidate and native fixture reproduce the pinned SBOM before
and after. Native path uses posix_spawn with explicit control/managed/anchor
directory FDs, empty environment and fixed dispatcher selector, without a
shell or Python in the executed native path. Three repetitions of each
native v1 relay, v2 text-fingerprint and 1 MiB literal boundary build and
inspect: 18 exact operations. The candidate literal image is never executed.

The parent records wait4 usage and samples only after the observed executable
is the dispatcher or a sealed memfd image. 321 live smaps_rollup samples,
106 dispatcher and 215 memfd. Small native build peaks sampled 852/856 KiB;
1 MiB build sampled 3,120 KiB RSS/PSS. Max native wall time 43.930 ms;
wait4 maxrss 18,192 KiB is a conservative reaped-process observation that
may include launch/pre-exec high-water and is not a native-only live RSS.
Short polling misses unsampled peaks. The native path does not measure every
possible native application/child or OS allocations.

Two actual frozen Node stdio suites (126/126 cases) execute in the same
network-isolated lab. External process-tree sampler enumerates PPid/starttime
from proc stat, reads resource details only for the owned root and discovered
descendants, checks PID starttime, and sums observed VmRSS by executable role.
The host does not expose task/children, so ancestry is a non-atomic process
table scan. 1,138 samples, 1,120 complete observed samples, 18 raced samples.
Max complete observed tree RSS 156,896 KiB (153.22 MiB), maximum observed three
processes. This includes Node and Python, and native children when sampled;
RSS sums can double-count shared pages, miss transient children or peaks,
and do not include all kernel/cache costs. Cgroup peak unavailable; no
unobserved metric is presented as zero. This is not fair equivalent timing
comparison of native calls versus the substantially larger full wire suite.

Illustrative lab envelopes selected for this rehearsal: native wall 5 s per
operation, wait4 maxrss 64 MiB; wire wall 90 s per suite, sampled complete
tree RSS 512 MiB. All observed checks pass. The synthetic excess tests
qualify decision refusal, not hard memory enforcement. Wall deadline
kills an owned timed-out child (wire process group); memory budgets are
offline decisions. Production-specific targets and hard cgroup limits
are unqualified. No managed modifications or gate promotion.

    ./r28by/measure.sh /private/candidate-wheel-dir /private/certifi.whl /private/new-observation.json

Measurements vary on replay. verify.sh checks pinned sources and actual
recorded raw evidence with mutation and budget-decision tests; it does not
rerun the full historical regression or certify a production resource peak.
