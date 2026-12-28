# PZRSUP01 bounded outcome ABI

Linux x86-64 only. Fixed selectors: build-v2, inspect, authority-snapshot, lab-as2m, lab-fsize512k, lab-nofile128, lab-timeout. FDs 0–5 required; 3–5 use frozen guard authority contract. FD1 must be writable, caller-owned regular mode 0600, single link, empty, offset zero, not append/nonblocking/direct. No arbitrary executable or selector. Empty child environment.

Little-endian header (128 bytes):
- 0: magic PZRSUP01 (8); 8: version 1 (u32); 12: header size 128 (u32).
- 16: selector ordinal (u32, order above); 20: outcome (u32); 24: raw Linux wait status (u32); 28: deadline ms (u32).
- 32: captured stdout bytes (u64); 40: stderr bytes (u64); 48: delivered payload bytes (u64); 56: elapsed monotonic ns (u64).
- 64: embedded guard SHA-256 (32); 96: payload SHA-256 (32).
- 128: payload (0–1048576 bytes); final 32 bytes: SHA-256 of header.

Outcome 0: success, raw wait zero, valid size, no stderr, payload captured stdout, exit 0. Outcome 1: nonzero wait, no payload, exit 10. Outcome 2: deadline at observed reap or kill/reap, no payload, exit 11; raw wait need not always be SIGKILL in a deadline race. Outcome 3: raw zero but invalid output size/stderr, no payload, exit 10. Captured counts each bounded 4 MiB. Setup/admission exit 1 or 3; incomplete delivery exit 14. Verify exact framing, both digests, selector, outcome invariants and actual supervisor exit. Unkeyed digests do not authenticate origin; no fsync/atomic publication guarantee. No cgroup/whole-tree or hard real-time guarantee. Deadline excludes setup and receipt delivery.
