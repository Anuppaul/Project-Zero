# R23-K-C — Native validated rollback
[Research report](../research/R23-K-C.md) · [CLI contract](ABI.md) · [Plan](PLAN.md)

- `rollback-native PARENT rollback EXPECTED`: static direct-byte executable, validates exact committed state and pinned previous stage, permits missing/corrupt current, clears previous and atomically advances generation.
- `layout.py`: literal instruction bytes and rel32/ELF packing; reuses exact canonical parser from R23-K-B and verified admission/publication routines from R23-K-A.
- Five `probe-*` executables: test-only SIGSTOP checkpoints; not production CLI.
- `./verify.sh`: checksum, executable/hex reproduction, integration, independent compatibility. `python3 bench.py` separately reproduces resource measurements. Python is external fixture/test tooling only, not runtime orchestration.
- R23-G remains a frozen comparison and operational fallback; no physical power-loss or production acceptance.

Use a disposable Linux x86-64 private directory and trusted immutable stage namespace. See ABI for constraints.
