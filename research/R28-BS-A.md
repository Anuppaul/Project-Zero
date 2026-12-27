# R28-BS-A — Offline historical advisory reconciliation

Status: bounded offline evidence; fresh candidate scan blocked.


This is independent partial progress while the exact updated candidate OSV query awaits explicit approval. No network query or dependency change is performed. The frozen BQ batch/raw advisory bodies and BR candidate closure are revalidated. All matching package ranges in all 34 captured public advisory records are checked, including separate MCP major-version branches; an explicit affected-version listing also blocks. Evaluation is restricted to the captured two-event PyPI ecosystem shapes, not a general OSV range implementation.

Of 34 original references, 32 are past a historical fixed event and two are past an inclusive last-affected boundary without a fixed event. 19 of 20 alias-connected groups have all references past a recorded fixed event; one PyJWT group lacks a fixed event. No candidate version is inside the captured affected ranges or explicitly listed affected. This is a historical comparison only: the source data are incomplete for newly discovered advisories, and these results do not independently establish that any remediation is secure. Fresh candidate advisory count remains null, not zero. BR's narrow local diagnostic provides additional behavioral evidence only.

The actual updated 29-package OSV screening remains unperformed, and dependency/production acceptance remains BLOCKED. Do not treat the negative historical range lookup as a fresh scan or promote any gate. The native DBES runtime and frozen release are unchanged.

Replay: `./r28bs-a/verify.sh --new-only`. Strict gate returns 3 even when checks pass. Default also checks the previous offline milestone suite and its complete frozen regression.

See [evidence](../r28bs-a/observation.json) and [owner decision](../r28bs-a/OWNER.md).
