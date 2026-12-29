# R28-CW — Cross-filesystem installed release qualification

Real Linux x86-64 cloud execution: eight combinations of ext4 and tmpfs
for the control, runtime and data parent directories. The unchanged R28-CN
bootstrap installs the exact R28-CM control plane; the installed manager
installs, verifies, activates, rolls back and reactivates the runtime.
The actual installed dispatcher builds and inspects a 1 MiB image and
confirms the build receipt. Every combination checks exact handoff bytes
against actual device/inode pairs, validates native receipts, compares
payloads byte-for-byte across all eight combinations, verifies denial of
disabled dispatch, and checks preserved control/runtime tree identities.
A fresh isolated public-lab authority fixture is checked after execution.

[Observed results](observation.json). Reproduce from an ext4 checkout with
an executable tmpfs at /dev/shm and the existing R28-R fixture prerequisites:

    ./r28cw/verify.sh

External Python/shell test tooling only; no change to native executable
bytes or prior evidence. tmpfs is volatile; these tests do not establish
physical power-loss persistence or all Linux filesystem compatibility.
No owner witness, production acceptance or independent audit is asserted
by these tests. Under the updated development policy, work continues without
waiting for a particular owner's desktop or physical hardware.
