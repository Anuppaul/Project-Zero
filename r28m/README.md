# R28-M · Verified native dispatch for optional CLI/MCP

A detached host overlay for unchanged R28-K control plane and R28-L static dispatcher. It adds operation-wide control leases, sealed dispatcher reuse, verified native calls and exact control/dispatcher receipts to both existing authoring generations.

- 87 CLI/MCP/concurrency groups including real MCP stdio, all ten tools and frozen CLI contract parity.
- 53 security groups including every control member mutation, directory modes, dispatcher sealing, no fallback, authority denial, rebinding and corruption after native receive but before publication.
- 218 R28-L native regression groups replayed exactly; no new native instructions, no compiler/assembler and no changes to prior native executable bytes.
- 358 test groups across the new qualification and prior replay.

Native runtime remains separate from optional Python protocol/framing and save orchestration. Run `./r28m/verify.sh` from repository root. See [ABI](ABI.md) for run examples, [dependencies](DEPENDENCIES.md) and [report](../research/R28-M.md). The earlier packaged R28-K host remains unchanged; explicitly use this overlay for verified dispatch. Public laboratory authority only, not a production release.
