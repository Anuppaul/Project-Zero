# R23-H · Active-stage static launch

Use a staged and activated R23-F/G release; obtain its generation and stage basename from R23-G status. Invoke the R23-H CLI with that identity and one allowlisted target. Input/output retain the native target protocol.

```sh
bash r23h/verify.sh
python3 r23h/test.py bench
```

See [ABI](ABI.md), [frozen plan](PLAN.md), and [report](../research/R23-H.md). External Python orchestration, unchanged sealed native executables; not a production installer or sandbox.
