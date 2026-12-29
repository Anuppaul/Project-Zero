# R28-CT — Target acceptance evidence

On 2026-12-29 the owner completed both Inventory Tally workflows on the
physical Ubuntu 26.04 x86-64 target using the R28-CQ collector. The
collector returned `SELF_ATTESTED_SESSION_PASS`. R28-BJ verification
then confirmed packet integrity and rechecked the native origin of both
reports. [Physical session summary](physical-summary.json)

The corrected Codex client passed 32 checks against a fresh installed
public-lab fixture using Codex CLI `0.180.0-alpha.5.1`. The read-only
thread exercised contract, build, validate, repair and explicit save
through both MCP catalog generations, including duplicate-save refusal.
The run used a fresh Codex home and made no model turns.
[Codex evidence](codex-evidence.json)

The R28-R harness reused the lab fixture path variable as the example
name, so its final fixture integrity check failed after successful tool
calls. This version retains the fixture path and uses a separate example
name while running the same protocol checks. The original R28-R client
and its pinned replay remain available for historical verification.

Both results are candidates for independent review. The physical
packet remains with the owner. Accessibility certification, hosted
model provenance and production acceptance remain open.

## Rerun the Codex check

Use a Python environment with the optional MCP SDK from
`r28m/requirements.txt` and the fixture signer's `cryptography`
dependency. Run from the checkout with Codex on PATH:

```bash
umask 077
run_dir=$(mktemp -d "$PWD/codex-thread-XXXXXXXX")
python3 -B r28r/lab_setup.py "$run_dir/lab"
python3 -B r28ct/codex-client.py --fixture "$run_dir/lab" \
  --work "$run_dir/codex" --report "$run_dir/codex-evidence.json" --require-thread
```

Exit 0 records a passing thread test. Exit 3 records a blocked read-only
sandbox. For a human-witnessed repeat, follow the
[physical session instructions](../r28bj/OWNER.md) using
`r28cq/owner_session_fix.py`.
