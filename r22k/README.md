# R22-K — descriptor-confined native package lifecycle

[ABI](ABI.md) · [Research report](../research/R22-K.md) · [Frozen plan](PLAN.md)

Run from repository root:
```sh
bash r22k/verify.sh
python3 r22k/bench.py
```

Example with a private root and inherited shell FD (bash):
```sh
d=$(mktemp -d)
install -m 600 r22h/network-sdk.bin "$d/old.pkg"
install -m 600 r22j/network-sdk-v1.1.bin "$d/new.pkg"
exec 9<"$d"
r22k/lifecycle 9 i old.pkg
r22k/lifecycle 9 u new.pkg
r22k/lifecycle 9 r old.pkg
exec 9<&-
rm -r -- "$d"
```

Direct x86-64 instruction literals in layout.py; Python packs bytes and relative offsets, tests and measures externally. Neither native manager nor loader is compiler/assembler output. The package code, SHA component and resolver derive from prior frozen research. Benchmarks use tmpfs, not physical disk. No nested paths; only a trusted Linux procfs environment. See limitations in the report.
