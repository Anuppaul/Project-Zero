# R22-F1 — independent paired hashing

[Research report](../research/R22-F1.md) · [Private staged ABI](PRIVATE-ABI.md) · [Original plan](PLAN.md) · [Follow-up plan](PAIR-PLAN.md)

Selected native executable is `pair-server` (6,450 bytes). Same inherited-FD invocation, PZE1 wire and ordered output contract as [R22-F](../r22f/ABI.md), 1–16 sessions. It overlaps two independent integer multiplication chains after each bounded poll sweep; exact FNV-1a per session. The original public R22-F engine remains frozen. Private staged engine is coupled to the wrapper, not a replacement public ABI. `server` is the retained readiness-reuse candidate, not the selected version; `diag-*` emit binary counters to stderr solely for diagnostic harness.

```sh
bash r22f1/verify.sh
mkdir -p /tmp/r22f-c /tmp/r22f1-results
cc -O3 -march=native -s r22f/baseline.c -o /tmp/r22f-c/dynamic
cc -O3 -march=native -s -static r22f/baseline.c -o /tmp/r22f-c/static
python3 r22f1/hash_probe.py /tmp/r22f1-results
python3 r22f1/bench.py /tmp/r22f1-results /tmp/r22f-c
python3 r22f1/pair_bench.py /tmp/r22f1-results /tmp/r22f-c
python3 r22f1/memory.py /tmp/r22f1-results
```

Native byte literals and Python layout/relocation only. GCC compiles the unchanged conventional C comparator, never Project Zero binaries. No remote listener, authentication, durability, physical Ubuntu or production claim.
