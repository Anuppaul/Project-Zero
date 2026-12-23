# R22-G — native multiplexed client progress

[ABI and local framing](ABI.md) · [Frozen plan](PLAN.md) · [Research report](../research/R22-G.md)

6,347-byte static Linux x86-64 ELF, embedding a 975-byte reusable raw client progress engine and exact R22-D2 bootstrap. One process handles 1–16 connected inherited Unix stream FDs. Prepare exact ordered stdin records (8-byte LE length followed by body per FD, then EOF); ordered 24-byte index/status/length/digest records emitted after all sessions complete. Same PZE1 wire as R22-E/F/F1. Broker establishes and exclusively hands over sockets.

```sh
bash r22g/verify.sh
mkdir -p /tmp/r22g-c /tmp/r22g-results
cc -O3 -march=native -s r22g/baseline.c -o /tmp/r22g-c/dynamic
cc -O3 -march=native -s -static r22g/baseline.c -o /tmp/r22g-c/static
python3 r22g/test.py /tmp/r22g-c
python3 r22g/bench.py /tmp/r22g-results /tmp/r22g-c
```

Native instructions are literal bytes, Python layout/relocation and external verification only. GCC builds conventional comparison only. No host dynamic user-space library, no listener/remote identity/durability/physical Ubuntu or production claim.
