# RC2 lab distribution and lifecycle

Exact Linux x86-64 RC2 package and separate native deploy/recovery/transition executables.
The deployment and recovery interfaces reuse the R28-B ABI with the RC2 fixed names and
archive pins documented in catalog.py. They are not generic installers.
The transition manager shares the private caller-owned release parent and state filename of
R28-C, and understands legacy RC1 state records plus the versioned RC2 state record.
The functional test uses disposable local directories and ephemeral test authority only.

Commands: status, activate, upgrade, rollback, core-version, core-catalog, core-build, core-inspect.
Upgrade is RC1 to RC2; rollback can restore the retained RC1 or deactivate a release with
no retained predecessor. The Core product version is unchanged by a distribution upgrade.
No release directory is overwritten. Refer to test_lifecycle.py for the local functional oracle.

This checkpoint verifies normal release transitions, not full fault/crash acceptance.
The native runtime is directly machine-byte authored; the Python sources are external
layout, package creation, and verification utilities. Optional authoring CLI/MCP transport
remains an external host adapter, not a native runtime dependency.

Production signing authority, external durable state, physical power-loss tests,
clean optional dependency attestation, hosted AI and physical desktop acceptance remain open.
