# R28-BU — owner-facing deployment decision and recovery rehearsal

External qualification tooling only. This stage cannot enable a production
deployment. A synthetic lab scope is a test discriminator, not an owner
signature, authenticated approval, token, or permission. Production requests
are denied unconditionally. The preflight decision checks the exact disabled
state, the pinned installed package tree and independent byte-exact backup.
It is a lab preflight result, not an activation permit or a service check.

The original candidate tree is independently copied into a private backup
directory. Backup and restoration use R28-BT's pinned package-tree identity,
exclusive no-overwrite creation, owner-private modes and cooperative lock.
The rehearsal deliberately corrupts the original installation AND distribution.
It disables the selection, refuses stale/unauthorized or malformed integrity
conditions, restores exclusively from backup into a fresh disabled lab,
rechecks the exact package closure, and runs the existing 112 JWT and 63
native stdio cases on the restored venv without external network.
An injected interruption before installation leaves a disabled partial target
that cannot be reused. Original artifacts are not overwritten by restore.

    ./r28bu/replay.sh /private/candidate-wheel-directory /private/certifi.whl

No production service, managed packages, CA, filesystem outside the temporary
lab, or credentials are altered by the protocol. The temporary lab is cleaned
after replay. Only aggregate evidence is published. The backup does not
include service data, configuration, secrets, running processes, OS, host
interpreter or native libraries; it cannot recover loss of the underlying
storage. No off-host backup, hostile same-UID writer, power-loss or physical
recovery claim. No production owner authorization or real restoration is
inferred. A production plan must verify a target-specific backup, service
quiescence and restoration/health criteria and obtain separate authorization.
