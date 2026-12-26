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
No release directory is overwritten. Refer to test_lifecycle.py for the normal functional
oracle and test_recovery.py for the complete failure, interruption and recovery matrix.

Authenticated records bind generation, whether the caller's parent and current/previous
profiles match exact pinned archive hashes, and direction. Pending cleanup removes only a
valid 176-byte private regular file after authentication; symlink, directory, hardlink,
wrong-mode or oversize residue is refused. Injected SIGKILL checkpoints, file/parent fsync
failures, rename/unlink/fsync denial, malformed signed records, corrupt active/current/
previous trees and stale or legacy-manager requests are refused or recovered as specified.
Active Core version/catalog/build/inspect run from a sealed memfd through the exact
published tree. In the unprivileged VM test environment, sealed active Core checks
use a Landlock read-confinement policy; unprivileged bwrap/user-namespace sealed-memfd
execution is blocked by AppArmor (AppArmor was not weakened; root VM runs passed for
prior namespace harnesses). Fresh VM replay passed all 117 package/SDK checks including
MCP with a clean RECORD inventory; historical host records remain historical evidence.

The native runtime is directly machine-byte authored; the Python sources are external
layout, package creation, and verification utilities. Optional authoring CLI/MCP transport
remains an external host adapter, not a native runtime dependency.

Production signing authority, external durable state, physical power-loss tests,
clean optional dependency attestation, hosted AI and physical desktop acceptance remain open.
