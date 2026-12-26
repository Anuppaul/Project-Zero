# R28-E — RC2 functional and recovery checkpoint

The actual successor archive is built from the pinned RC1 and R28-D host artifacts.
Run `sh verify.sh` from any directory for the frozen package and native functional replay.
Package contents, SDK fixtures, three independent applications, five host CLI
operations and all eight MCP tools are tested against the actual extracted RC2 package.
The lifecycle test uses both actual releases, including legacy activation, upgrade,
rollback and direct RC2 activation. The recovery test covers authenticated malformed
records, state/tree integrity, pending residue safety, SIGKILL checkpoints, fsync and
syscall failures, target corruption, legacy-manager refusal and active Core admission.
Fresh `project-zero-dev` VM replay (Python 3.14.4, `mcp==1.29.0`, clean
dependency inventory: 29 packages, 46 edges, 943 hashed RECORD files, 0 issues,
33 license-file references): **117 package/SDK checks including all 9 MCP
checks, 16 lifecycle checks and 225 recovery checks passed**.
The unprivileged VM environment still blocks bwrap/user-namespace sealed-memfd
execution under AppArmor (root VM runs passed for prior namespace harnesses);
sealed active Core checks use Landlock read confinement and no fresh
unprivileged chroot pass is claimed. Earlier development-host records (missing
optional `mcp`, 108 non-MCP fresh checks, and one observed certifi RECORD
mismatch) are retained as historical evidence; they are not current VM results.
No independent wheel hash lock, vulnerability scan, legal certification,
physical host or production qualification is claimed.
See [ABI](ABI.md), [release gates](RELEASE-GATES.md), [report](../research/R28-E.md).
