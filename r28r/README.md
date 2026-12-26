# R28-R · Release acceptance audit
[Audit ledger](gate-audit.json) · [Research](../research/R28-R.md) · [plan](PLAN.md) · [Node evidence](node-evidence.json) · [Codex evidence](codex-evidence.json) · [dependency evidence](dependency-evidence.json).

The unchanged R28-Q release is the baseline. This milestone contains external verification tooling only, not a new production runtime. Run `./r28r/verify.sh` for fresh client/evidence checks and full R28-Q prior replay. `./r28r/verify.sh --new-only` skips only that separately retained prior replay. `python3 -B r28r/audit.py --out ./new-audit.json --require-production` must return 3 while production prerequisites remain open.

## Independent external operator acceptance
Prerequisites: trusted checkout at this milestone; Linux x86-64, Python 3 and optional MCP 1.29.0, cryptography (public lab fixture signing only), Node.js for independent wire checks, Codex CLI for real actual discovery/thread calls, appropriate OS namespace support for isolated tests. No secrets, auth forwarding or changes to user's actual Codex config. Fresh directories inside the checkout or another caller-owned private working location; do not use an existing production installation. Software can check Ubuntu/version but cannot establish physical hardware or provider provenance by assertion.

### Create public-lab fixture and current local client checks

    python3 -B r28r/lab_setup.py ./acceptance-lab
    node r28r/wire-client.mjs ./acceptance-lab ./acceptance-lab/wire-out "$(command -v python3)"
    python3 -B r28r/codex-client.py --fixture ./acceptance-lab --work ./acceptance-lab/codex --report ./codex-owner.json --require-thread
    python3 -B r28r/dependencies.py ./acceptance-lab ./dependency-owner.json

The fixture installs all three exact native domains and RC2/current payloads, then activates current using reproducible public lab identities only. Strict Codex returns 3 on blocked read-only thread; no fallback, no model turn. Observed native map denial is recorded rather than zero. Inspect optional package RECORD issues; do not alter the managed certificate bundle or infer compromise from RECORD alone.

### Physical Ubuntu 26.04 GUI receipt

    python3 -B r28r/physical.py --fixture ./acceptance-lab --report ./physical-owner.json --interactive --witness-physical

Run personally on an actual Ubuntu 26.04 x86-64 4 KiB physical desktop with an authorized local X11 session. The witness flag is your explicit statement that this is physical hardware, not something the software independently verifies. The tool reads only the authorized local MIT cookie for this X11 connection, never logs it; no xhost or policy changes. Follow the live clicks, exports and close sequence. Exact two CSV rows and exit are checked, receipt is self-attested GUI observation; keyboard-only/AT-SPI and real accessibility remain open in this frozen GUI. Wayland-only or missing local socket/cookie reports BLOCKED. Do not run with an unauthenticated or remote display.

### Hosted model artifact challenge (actual provider access required)
[Challenge instructions](HOSTED-CHALLENGE.md). This checks a narrow challenge-bound native program, patch and explicit save from the actual host workflow; no model calls made in this lab. Synthetic oracle receipt is explicitly not hosted evidence. Actual provider provenance requires separately reviewed sanitized evidence. Return only receipt JSON and approved minimal provenance; never send CODEX_HOME, auth, cookies, raw logs, private paths or credentials.

## Gate disposition
The 7/7 Core and 7/7 SDK bounded lab milestones remain intact; 20 audit dispositions are not a percentage or completion count. Production trust, dependency attestation, physical/hosted, accessibility, physical durability and final comparisons remain open; original OS not started. R28-S should close the feasible native GUI keyboard/focus/WM-close gap in a distinct revision without modifying frozen payloads.
