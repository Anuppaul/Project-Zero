# R28-E — RC2 functional checkpoint

The actual successor archive is built from the pinned RC1 and R28-D host artifacts.
Run `sh verify.sh` from any directory for the frozen package and native functional replay.
Package contents, SDK fixtures, three independent applications, five host CLI
operations and all eight MCP tools are tested against the actual extracted RC2 package.
The lifecycle test uses both actual releases, including legacy activation, upgrade,
rollback and direct RC2 activation. No physical host or production qualification is claimed.
See [ABI](ABI.md), [release gates](RELEASE-GATES.md), [report](../research/R28-E.md).
