# Resource enforcement boundary

This is an external prlimit-based native lab qualification: the final DBES
native binaries are unmodified, and prlimit/Python are not added to the
delivered runtime. Actual production limits require owner-approved target
profiles, service/workload budgets and whole-process-tree controls, including
CPU exhaustion and process recovery evidence. No actual managed service was
stopped, deployed, or restored. Physical, dependency/CA authorization,
independent review, and production acceptance gates remain open.

Next: design and qualify a direct-machine-code fixed-authority resource
guard (new non-frozen candidate), with explicit kernel limits and bounded
outcome reporting, while preserving all existing frozen artifacts.
