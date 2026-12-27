# R28-BT — same-host isolated candidate distribution and rollback qualification

External owner-operated research harness, not DBES runtime, not a package
manager, and not a production installer. R28-BR's fresh, exact wheel/RECORD
materialization feeds a private directory bundle, copied without overwrite
into a newly created venv. A canonical manifest binds relative paths, directory
entries, normalized owner-private modes, file lengths and SHA-256 hashes.
Only aggregate manifest digest, counts, and results are published. No wheel or
copied managed package payload is distributed through GitHub.

The local owner-private state contains a monotonic epoch and selected identity.
Selection requires the exact installed package tree; a stale expected state
is refused. Exclusive advisory locking serializes cooperating operators.
State replacement uses a temporary file, file fsync, rename, directory fsync
and readback. Rollback is to DISABLED, never to the older vulnerable baseline.
It is possible to disable a damaged candidate. An injected failure before
rename verifies the previous state is unchanged. Partial installation occupies
its private slot and is not reused.

The test harness exercises the installed venv directly (not via a launcher),
in a network namespace without external network, against the existing JWT and
native stdio fixtures. It verifies closure metadata, compares actual results,
and rechecks the package tree. Final selection is DISABLED. The venv scaffold,
host interpreter, OS and native library dependencies remain host-provided.
The digest is over package files and directory paths, not the whole OS or venv.
The exact observed digest is pinned on subsequent replays before installation.

Replay on the historical host with the three already verified wheels:

    ./r28bt/replay.sh /private/mcp-and-pyjwt-wheel-directory /private/certifi.whl

The replay uses a fresh private temporary directory and cleans it after
qualification. The directory bundle is intentionally not a portable installer.
No dependency/network fetching is done. The previously authorized OSV result
is historical evidence, not a new query or general security certification.

Trust boundary: same owner and private workspace, no concurrent hostile
same-UID writers, trusted host interpreter, trusted predecessor evidence.
No defense against privileged writers, filesystem/media failure, unexpected
power loss, operating system compromise, post-selection tampering, or already
running processes is established. The pointer does not launch, stop or route
any service. Only pre-rename failure was injected; a failure after rename may
have changed state and requires readback, not an assumed rollback. No production
restoration, distribution signing, or portable target-host qualification claimed.
