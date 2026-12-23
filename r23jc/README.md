# R23-J-C relative candidate · superseded by absolute timerfd

**Retained experiment only, not the selected implementation.** A controlled pre-wait stop reproduces stale relative timeout after resume; see [absolute final](../r23jc-abs/) and [report](../research/R23-J-C-RELATIVE.md).

One monotonic 10-second budget for shared-lock admission, verifier and target, preserving J-B compatibility and J-A direct-child death protection. Distinct lock/verifier/target timeout diagnostics and direct-child reap. This is a bounded lab result, not arbitrary I/O or real-time execution guarantee.

```sh
bash r23jc/verify.sh reproduced
python3 r23jc/bench.py
# Optional frozen J-B negative baseline (writes raw evidence):
python3 r23jc/deadline.py --baseline
```

Use disposable copies for reproductions; scripts write raw results in run/. The candidate launch-active is for research comparison; launch-probe, lifecycle-probe and wait-probe are test-only. [ABI](ABI.md) · [Plan](PLAN.md) · [Report](../research/R23-J-C-RELATIVE.md) · [Raw deadlines](run/deadline-2.csv) · [Raw timing](run/benchmark.csv). Python is external byte packing/setup/fixtures/benchmark only, no compiler/assembler.
