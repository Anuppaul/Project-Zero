# R23-J-C · Selected native absolute operation deadline

One absolute kernel timer for lock admission, verifier and target. Same J-B CLI and J-A lifecycle. The [relative candidate](../r23jc/) passed ordinary tests but its stale pre-wait timeout race was reproduced; here kernel timer readiness survives coordinator stops.

```sh
bash r23jc-abs/verify.sh reproduced
python3 r23jc-abs/race.py r23jc-abs/run/race-reproduced.csv
python3 r23jc-abs/bench.py
```

Use disposable copies when reproducing, scripts write evidence in run/. launch-active is the only ordinary-use executable; launch-probe, lifecycle-probe, wait-probe are test-only. Race requires the frozen relative wait-probe from r23jc as comparison. [ABI](ABI.md) · [Plan](PLAN.md) · [Report](../research/R23-J-C.md) · [Raw race](run/race-2.csv) · [Raw deadline](run/deadline-2.csv) · [Raw timing](run/benchmark.csv). External Python byte layout/setup/test tools only; no compiler/assembler.
