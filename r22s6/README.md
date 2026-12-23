# R22-S6 — broker-death recovery at transaction boundaries

[Research](../research/R22-S6.md) · [Plan](PLAN.md) · [Verification](run/verify.txt)

Canonical handoff retains the S5 CLI, broker lifetime handle, role and signed Q wire protocol. Adds broker liveness checks before response construction and before response write. Listener remains byte-identical. Neither liveness checks nor supervisor termination can atomically roll back valid committed state; after uncertain acknowledgment, reconnect through a new trusted broker and query the signed current sequence before retrying. A stale stage never becomes active because of a query; a valid next advance can replace it.

The independent external recovery fixture generator emits eight distinct temporary native byte images with compile-time self-SIGSTOP instrumentation at specific boundaries. No runtime fault-injection option or checkpoint code exists in canonical executables. Fixture hashes are recorded in [fixture-sha256.txt](run/fixture-sha256.txt); fixture executables are generated locally under a temporary directory and never distributed as production executables.

```sh
bash r22s6/verify.sh
python3 r22s6/bench.py
python3 r22s6/resources.py
```

The fixture harness starts independent brokers, uses disposable private roots, interrupts real workers, verifies exact signed tickets/responses, clean reaping, and recovery with a new broker. Includes both deployment IDs and starting with empty/existing authority state. Results are process-failure evidence, not power-cut persistence or exhaustive interleaving proof. Host AF_UNIX named listener gate and physical Ubuntu verification remain pending.
