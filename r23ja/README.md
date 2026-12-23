# R23-J-A · Native direct-child death lifecycle

A preserved R23-I byte-authored launch coordinator with explicit direct-child parent-death protection and signal policy. The lab fixture proves the old H/I orphan-commit gap and exercises real process deaths at native checkpoints; not atomic revocation or a production installer.

```sh
bash r23ja/verify.sh
python3 r23ja/bench.py
```

[Contract](ABI.md) · [Frozen plan](PLAN.md) · [Report](../research/R23-J-A.md) · [Raw lifecycle](run/lifecycle-1.csv) · [Raw timing](run/benchmark.csv). Production `launch-active` is the only ordinary-use executable. `launch-probe` and `lifecycle-probe` are test-only.
