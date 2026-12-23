# R22-G-ALT — supplemental native multiplexed client

[Plan](PLAN.md) · [ABI](ABI.md) · [Measured research](../research/R22-G-ALT.md)

Independently tested from the R22-F1 parent; canonical R22-G arrived while this
experiment ran and remains selected. No repeatable alternate performance win.

983-byte direct-machine-byte client engine and 6,355-byte static Linux x86-64
ELF. No external user-space shared libraries. Up to 16 bounded client sessions
in a single process, exact PZE1 receipt and EOF, immutable source span and
per-session one-second deadline. Source is framed stdin (see ABI), output
ordered status records. Requires broker-provided connected Unix stream FDs.

```sh
bash r22g-alt/verify.sh
mkdir -p /tmp/r22g-alt-c /tmp/r22g-alt-results
cc -O3 -march=native -s r22g-alt/baseline.c -o /tmp/r22g-alt-c/dynamic
cc -O3 -march=native -s -static r22g-alt/baseline.c -o /tmp/r22g-alt-c/static
python3 r22g-alt/test.py /tmp/r22g-alt-c
python3 r22g-alt/bench.py /tmp/r22g-alt-results /tmp/r22g-alt-c
python3 r22g-alt/bench.py /tmp/r22g-alt-results
```

Python lays out literal machine bytes, relative displacements, ELF and runs
external tests; C compiler is for conventional comparison only. Benchmarks
require Linux socketpairs, /proc child observations, CPU affinity and a
compatible kernel vDSO for bound R22-E. The benchmark peer and clock are not
part of native executable. No remote identity, durability, physical desktop
or release claim.

Direct comparison against exact published canonical R22-G binary (hash checked):

```sh
python3 r22g-alt/canonical_compare.py /tmp/r22g-alt-results
```
