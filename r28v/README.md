# R28-V — bounded native display peer liveness and cancellation

[Research](../research/R28-V.md) · [ABI](ABI.md) · [Dependencies](DEPENDENCIES.md) · [Plan](PLAN.md) · [Actual TCP Xorg screenshot](resize.png) · [Filesystem external gate](local-gate.json)

Inventory Tally v6, separate direct-machine-byte revision. Fixed monotonic deadlines for cookie, owned nonblocking connect, startup, complete records, display sends and draw batch, keymap reply and periodic X11 GetInputFocus heartbeat. Healthy idle GUI remains usable. Explicit timeout exit 4 and native SIGINT/SIGTERM termination 130/143. Existing counter, explicit export, geometry and normal close semantics preserved.

Run `./r28v/verify.sh` in an authorized Linux x86-64 lab. `--new-only` omits the separately retained full R28-U replay. Actual local Unix path is still an independent gate; `--require-local` returns 3 if that gate is blocked, not a failure of supported liveness. For retained external evidence:

    python3 -B r28v/test.py ./.r28v-owner-work ./.r28v-owner-evidence

Fresh caller-owned directories only, disposable public lab installation, private Xorg and reviewed native copies. The peer tests are deterministic fault injection; actual Xorg liveness checks stop/resume only the private disposable server. Do not point them at a host or production display. No physical, arbitrary stdout hard deadline, desktop-WM/accessibility, hosted model or production certification.
