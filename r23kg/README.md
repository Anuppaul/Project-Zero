# R23-K-G — native read-only admission-to-index

One static native coordinator encapsulates the four existing exact native binaries. The user-facing transport is a connected Unix SEQPACKET socket, not a terminal stdout stream; receive one index and the exact validated sealed decoded TAR FD. See [ABI](ABI.md) and [research report](../research/R23-K-G.md).

External Python is only layout, fixture, oracle and test/benchmark glue. The native workflow uses existing E libsodium/system loader dependencies. No compiler or assembler, no extraction.

From repository root:
```sh
./r23kg/verify.sh
python3 r23kg/fault.py /tmp/kg-fault.csv
python3 r23kg/bench.py
```

The verify script runs one full signed-record integration suite, socket checks, prior KE/KF regressions and rebuild/hex checks. The fault harness generates temporary **test-only** SIGSTOP checkpoint variants to exercise downstream failure handling, and uses the unchanged production binary for stalled admission, child death and deadline trials. An optional ptrace attempt was blocked in the lab; see run/ptrace-refusal.txt. The transport suite records a skipped standalone-socket scenario if the lab rejects socket creation.
