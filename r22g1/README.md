# R22-G1 — bounded private client send optimization

[Research report](../research/R22-G1.md) · [Plan](PLAN.md) · [Public ABI (unchanged)](../r22g/ABI.md)

Selected `client-64k`: 6,347-byte static Linux x86-64 ELF, same SDK, same PZE1 wire, same ordered local records. The embedded private engine changes only a body-send limit immediate from 4 KiB to 64 KiB. One network syscall per progress call remains; hashes actual sent bytes, checks deadlines before/after attempted syscall and strictly verifies receipt and EOF. Every active peer receives one visit per poll cycle. The public R22-G engine remains 4 KiB and is unchanged. `client-16k` retained as measured alternative. Larger private quantum changes per-visit work; no public ABI change or universal latency claims.

```sh
bash r22g1/verify.sh
mkdir -p /tmp/r22g1-c /tmp/r22g1-results
cc -O3 -march=native -s r22g/baseline.c -o /tmp/r22g1-c/dynamic
cc -O3 -march=native -s -static r22g/baseline.c -o /tmp/r22g1-c/static
python3 r22g1/bench.py /tmp/r22g1-results /tmp/r22g1-c
# Optional diagnostic; needs ptrace permission:
python3 r22g1/profile.py /tmp/r22g1-results/profile.csv /tmp/r22g1-c
```

Internal source preload remains outside network deadline; output is not durable. Laboratory only.
