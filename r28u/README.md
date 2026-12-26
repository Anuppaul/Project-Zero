# R28-U — native transport admission (partial: local filesystem gate blocked)

[Research](../research/R28-U.md) · [ABI](ABI.md) · [Plan](PLAN.md) · [Dependencies](DEPENDENCIES.md) · [Actual TCP Xorg screenshot](resize.png) · [Gate record](local-gate.json)

Inventory Tally v5 is a distinct direct-machine-byte revision. Full stdin cookie framing precedes path connection; validated connected blocking stream descriptor before any setup write; native exact sockaddr length, CLOEXEC path socket, successful-write cookie-buffer clearing. Frozen v4, SDK catalog and release artifacts unchanged.

Run `./r28u/verify.sh` for fresh supported lab tests and full prior R28-T replay. `--new-only` skips only separately recorded prior replay. The default verifies the supported evidence and explicitly reports whether real filesystem-path acceptance is blocked. A successful default script is **not** a successful local filesystem gate. For strict acceptance on an authorized Linux x86-64 host with AF_UNIX socket creation permitted:

    ./r28u/verify.sh --new-only --require-local

Strict command exits 3 if either actual local Xorg or filesystem-path peer prerequisite is blocked; any failed functional test is a hard failure. This does not attempt to alter sandbox policy. For retaining fresh external evidence (including local screenshots if successful):

    python3 -B r28u/test.py ./.r28u-owner-work ./.r28u-owner-evidence

Use fresh caller-owned private paths; inspect `local-gate.json` and both local/path reports. The external tests set up a disposable public lab release, execute only reviewed native copies, isolate network/user namespaces and, for local Xorg, a mount namespace with private /tmp. Do not run against a production display or change host permissions. Actual path scripts remain unexecuted beyond the blocked prerequisite in the current environment.

Physical Ubuntu desktop, full real WM/accessibility, provider and production gates remain open.
