# R22-D · Reusable native network context
[ABI](ABI.md) · [Plan](PLAN.md) · [Research](../research/R22-D.md)

Four callable entries: initialize/validate, exact receive, exact send, check EOF. Shared 32-byte caller context. Two tiny independent native ELF consumers embed the identical component and exchange PZ22 / ACK! over a broker socketpair.

```sh
bash r22d/verify.sh
cc -O3 -march=native -shared -fPIC r22d/baseline.c -o /tmp/r22d-c.so
python3 r22d/test.py /tmp/r22d-c.so
python3 r22d/bench.py /tmp/r22d-samples.csv /tmp/r22d-c.so
```

The C compiler creates only the comparison library. Native component reuses R22-C literal byte suffix, with three explicitly checked context displacement substitutions, and new literal ABI wrapper bytes. Python packs bytes, patches relative branches and ELF layout. No machine instructions assembled/compiled for native output. Fixture binaries accept a single digit inherited descriptor 3–9; not public networking applications.

The native direct-call benchmark lost every median cell to optimized C; see raw evidence. No production release claim.
