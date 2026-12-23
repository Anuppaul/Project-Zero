# R23-C-ALT: verified launch of two frozen static SDK components

2,317-byte direct-machine-byte launcher; no shared libraries at runtime. The component is copied to an anonymous executable memfd, sealed before hashing readback, and executed by descriptor rather than pathname. Only two exact R23-A storage readers are selectable.

From the repository root (Linux x86-64, supported memfd/openat2 policy, SSE4.2):
```sh
python3 r23a/pack.py extract r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz /path/to/new-profile
./r23c-alt/launch /path/to/new-profile c /path/to/private-store
./r23c-alt/launch /path/to/new-profile s /path/to/private-store > snapshot.pzt
bash r23c-alt/verify.sh
```

Keep the launcher outside the selected profile. The existing storage ABI and status codes remain unchanged. See [ABI](ABI.md), [plan](PLAN.md), [technical report](../research/R23-C-ALT.md), and [raw data](run/). This is not a general installer, publisher signature, runtime sandbox or release gate completion. The diagnostic executable is solely for the checkpoint harness and will stop until externally resumed.

This independent alternative was developed from R23-B before the concurrent canonical R23-C publication. It contributes exhaustive per-byte mutation and measured memory/first-output data; it is narrower (two read-only components) and weaker (four seals, no no-new-privs or non-stdio-FD cleanup). Use the canonical R23-C implementation for continued research. Benchmark separately with `python3 r23c-alt/test.py --bench --output /path/to/results`.
